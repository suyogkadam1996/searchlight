"""The web app: Clara searches the shop, Lena sees how good the search is.

    streamlit run ui/app.py
"""

import json
import os
import re
import sys
from pathlib import Path
from uuid import uuid4

import psycopg
import streamlit as st
from psycopg_pool import ConnectionPool, PoolTimeout

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# On Streamlit Cloud, the address of the database comes from its settings page.
try:
    for _name, _value in st.secrets.items():
        if isinstance(_value, str):
            os.environ.setdefault(_name, _value)
except Exception:  # no secrets file: on our own computer, it is in the environment
    pass
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

from searchlight import demo, exam, final, meaning  # noqa: E402
from searchlight.search import article_number, by_meaning, by_words, together  # noqa: E402
from searchlight.shop import Shop  # noqa: E402
from searchlight.spelling import Speller  # noqa: E402
from searchlight.users import sign_in  # noqa: E402

PAGE = 10        # products at once
MOST = 50
LONGEST = 200    # letters in a search
FILTERS = {"color": "Color", "material": "Material", "style": "Style", "rating": "Rating", "kind": "Kind"}
ROLES = {
    "customer": ("Customer", "Runs a small hotel and looks for something in OakRoom's online shop"),
    "shop": ("Online shop", "Looks after the shop. Sees how good the search is, and which searches go wrong"),
}


# --- Starting ---------------------------------------------------------------------------------

@st.cache_resource(show_spinner="Opening the shop. After a long sleep, this takes a minute or two...")
def start_up():
    """Runs once, when the app starts: the database, the model, the dictionary."""
    pool = ConnectionPool(demo.direct(os.environ["DATABASE_URL"]), min_size=1, max_size=5, timeout=60,
                          kwargs={"autocommit": True}, check=ConnectionPool.check_connection, open=True)
    with pool.connection() as conn:
        if not demo.prepare(conn):
            raise LookupError("The shop has no products yet. See docs/development.md, \"Put it online\".")
        model = meaning.BgeSmall() if meaning.ready(conn) else None
        # The suggestions go to the browser once, so they appear at every letter without asking the server.
        suggestions = [text for text, in conn.execute("SELECT text FROM suggestions ORDER BY products DESC, text")]
        return pool, model, Speller.load(conn), suggestions, demo.departments(conn)


def plain(text: str) -> str:
    """Show text from a product or a visitor as text, not as formatting, links or pictures."""
    return "".join("\\" + c if c in "\\`*_{}[]()#+-.!|<>~$:" else c for c in text)


def nice(name: str) -> str:
    """The catalogue writes everything in small letters, with spaces before commas: "it ' s soft , warm"."""
    name = name.replace(" ,", ",").replace(" .", ".").replace(" ''", '"')
    name = re.sub(r"\s+(['’])\s*(s|t|re|ll|ve|d|m)\b", r"\1\2", name)
    return plain(name[:1].upper() + name[1:])


# --- Sign-in ----------------------------------------------------------------------------------

def let_in(conn: psycopg.Connection, email: str, password: str) -> bool:
    user = sign_in(conn, email, password)
    if user:
        st.session_state.setdefault("visit", uuid4().hex)  # stays the same when they come back as somebody else
        st.session_state.user = user
    return user is not None


def sign_in_page(conn: psycopg.Connection):
    _, middle, _ = st.columns([1, 3, 1])
    with middle:
        st.title("🔦 Searchlight")
        st.caption("A shop search that understands what people mean, not only the words they type. "
                   "42,994 real products.")
        with st.form("sign-in"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Sign in", type="primary"):
                if let_in(conn, email, password):
                    st.rerun()
                st.error("Wrong email or password.")
        with st.container(border=True):
            st.markdown(f"**Demo accounts** · password `{demo.PASSWORD}`")
            for user in demo.ACCOUNTS:
                left, right = st.columns([3, 1], vertical_alignment="center")
                role, what = ROLES[user.role]
                left.markdown(f"**{role}** · `{user.email}`  \n{what}")
                if right.button(f"Sign in as {user.name}", key=user.email, width="stretch"):
                    if let_in(conn, user.email, demo.PASSWORD):
                        st.rerun()
                    st.error("This demo account isn't set up.")
            st.caption("Tip: search for something as Clara. Then sign out, and see as Lena what the shop learns from it.")


# --- Clara: the shop ----------------------------------------------------------------------------

def look_for(text: str | None):
    """Start a new search, also from a button."""
    st.session_state.update(box=text, chosen={}, limit=PAGE, as_typed=False, logged=None, picked=None)


def typed_new():
    look_for(st.session_state.box)


def toggle(facet: str, value: str):
    values = st.session_state.chosen.setdefault(facet, [])
    values.remove(value) if value in values else values.append(value)
    st.session_state.limit = PAGE


def shop_page(conn, shop: Shop, suggestions: list[str], departments: dict):
    for name, value in {"box": None, "chosen": {}, "limit": PAGE, "as_typed": False, "logged": None, "picked": None}.items():
        st.session_state.setdefault(name, value)
    st.title("OakRoom online shop")
    st.selectbox("What are you looking for? Type it and press Enter.", suggestions, key="box", on_change=typed_new, accept_new_options=True,
                 filter_mode="contains", placeholder="Type anything, for example: bed for my puppy", icon="🔎")
    text = (st.session_state.box or "").strip()[:LONGEST]
    if text:
        results(conn, shop, text)
    else:
        first_page(departments)


def first_page(departments: dict):
    st.markdown("**Try one of these**, or type your own words:")
    with st.container(horizontal=True):
        for example in demo.EXAMPLES:
            st.button(example, key=f"example {example}", on_click=look_for, args=(example,))
    st.subheader("What the shop sells")
    columns = st.columns(3)
    for number, (name, icon) in enumerate((n, i) for n, i in demo.TILES if n in departments):
        with columns[number % 3].container(border=True):
            number_of_products, kinds = departments[name]
            st.markdown(f"{icon} **{plain(name)}**  \n{number_of_products:,} products")
            with st.popover("Look inside", width="stretch"):
                for kind, many in kinds:
                    st.button(f"{plain(kind)} ({many:,})", key=f"{name} {kind}", width="stretch", type="tertiary",
                              on_click=look_for, args=(kind,))
    st.caption("The products are real and come from WANDS, a public collection by Wayfair. It has no prices and no "
               "pictures. OakRoom is made up, and nothing can be bought here.")


def results(conn, shop: Shop, text: str):
    state = st.session_state
    answer = shop.search(text, state.limit, state.chosen, state.as_typed)
    st.button("← Back to all departments", type="tertiary", on_click=look_for, args=(None,))
    if state.logged is None:
        state.logged = demo.remember(conn, state.visit, text, answer)
    filter_bar(shop, answer)
    if answer.corrected:
        left, right = st.columns([3, 2], vertical_alignment="center")
        left.info(f"Showing results for **{plain(answer.corrected)}**")
        right.button(f"Search for “{plain(text[:40])}” instead", on_click=lambda: state.update(as_typed=True, limit=PAGE))
    if answer.unknown and answer.hits:
        st.caption(f"No product has the word {', '.join(f'“{plain(word)}”' for word in answer.unknown)}, "
                   "so we looked for a similar meaning.")
    if not answer.hits:
        st.warning("Nothing found. Try other words" + (", or remove a filter on the left." if state.chosen else "."))
        return
    details = {row[0]: row[1:] for row in conn.execute(
        "SELECT id, description, rating, ratings FROM products WHERE id = ANY(%s)", ([hit.id for hit in answer.hits],))}
    for place, hit in enumerate(answer.hits, 1):
        description, rating, ratings = details[hit.id]
        with st.container(border=True):
            left, right = st.columns([5, 1], vertical_alignment="center")
            stars = f" · ⭐ {rating:.1f} ({ratings:,})" if ratings and rating else ""
            left.markdown(f"**{nice(hit.name)}**  \n{plain(hit.kind) or 'Other'}{stars} · `{article_number(hit.id)}`")
            if description:
                left.caption(nice(description[:170]) + ("…" if len(description) > 170 else ""))
            if state.picked == hit.id:
                right.markdown("✅ **Chosen**")
            else:
                right.button("This one!", key=f"pick {hit.id}", width="stretch", on_click=choose, args=(hit.id, place),
                             help="Tells the shop that the search was good")
    if state.limit < MOST and len(answer.hits) == state.limit:
        st.button("Show more", on_click=lambda: state.update(limit=state.limit + PAGE))
    if any(hit.places for hit in answer.hits):
        with st.expander("How was this found?"):
            st.markdown("Two helpers looked at the same time. **Words** compares letters, **Meaning** compares ideas "
                        "with a small AI. A product that both like moves up.")
            st.dataframe([{"Place": place, "Product": hit.name, "Words had it on": hit.places.get("words"),
                           "Meaning had it on": hit.places.get("meaning")} for place, hit in enumerate(answer.hits, 1)],
                         hide_index=True, width="stretch")
            st.caption("Empty: this helper didn't have it among the best 100.")


def choose(product: int, place: int):
    st.session_state.picked = product
    with start_up()[0].connection() as conn:
        demo.pick(conn, st.session_state.visit, st.session_state.logged, place)


def filter_bar(shop: Shop, answer):
    chosen = st.session_state.chosen
    counted = shop.filters(answer)
    if not counted and not any(chosen.values()):
        return
    with st.sidebar:
        st.markdown("### Filters")
        if any(chosen.values()):
            st.button("Remove all", on_click=lambda: st.session_state.update(chosen={}, limit=PAGE), width="stretch")
        for facet, title in FILTERS.items():
            numbers = dict(counted.get(facet, []))
            options = dict.fromkeys([*chosen.get(facet, []), *numbers])
            if not options:
                continue
            with st.expander(title, expanded=facet in ("color", "material") or bool(chosen.get(facet))):
                for value in options:
                    st.checkbox(f"{plain(value)} ({numbers.get(value, 0)})", key=f"{facet}={value}",
                                value=value in chosen.get(facet, []), on_change=toggle, args=(facet, value))
        st.caption(f"The numbers count the best {len(answer.products)} products for this search.")


# --- Lena: how good is it? ------------------------------------------------------------------------

@st.cache_data
def exam_result() -> dict | None:
    file = ROOT / "data/exam/final.json"
    return json.loads(file.read_text()) if file.exists() else None


def quality_page(conn, shop: Shop):
    st.title("How good is our search?")
    one, two, three = st.tabs(["🎓 The marks", "🔍 Compare the two helpers", "📝 What customers typed"])
    with one:
        marks()
    with two:
        compare(conn, shop)
    with three:
        what_they_typed(conn)


def marks():
    saved = exam_result()
    if not saved:
        st.info("The final exam wasn't taken yet.")
        return
    found = {way: [exam.Result(**row) for row in rows] for way, rows in saved["results"].items()}
    average = {way: {what: exam.average([getattr(r, what) for r in rows]).value for what in ("order", "found", "any_right")}
               for way, rows in found.items()}
    st.markdown("**240 real searches** that the program had never seen, asked once. People had marked the right products.")
    first, second, third = st.columns(3)
    first.metric("Searches that show a right product", f"{average['shop']['any_right']:.0f} of 100",
                 border=True, help="At least one right product among the first ten")
    second.metric("Best products on top", f"{average['shop']['order']:.1f} of 100",
                  f"{average['shop']['order'] - average['words']['order']:+.1f} compared with words alone", border=True,
                  help="NDCG at 10: right products count more on the first places")
    third.metric("Time for one search", f"{sorted(saved['times']['shop'])[len(saved['times']['shop']) // 2] / 1000:.2f} s",
                 border=True, help="In the middle, on a small free computer. The web app can be slower.")
    titles = {"simple": "Simple: every word must be there", "words": "Words alone", "shop": "Words and meaning (our shop)",
              "judge": "The same, with a second AI (not used)"}
    st.dataframe([{"Way of searching": titles[way], "Best products on top": round(values["order"], 1),
                   "Right products found": round(values["found"], 1),
                   "At least one right product": round(values["any_right"], 1)} for way, values in average.items()],
                 hide_index=True, width="stretch")
    st.markdown("**Our goals**, written down before the exam:")
    for verdict in final.verdicts(found, saved["times"], saved["article numbers right"]):
        st.markdown(f"{'✅' if verdict.passed else '❌'} {verdict.question} **{plain(verdict.answer)}**")
    nothing = [saved["searches"][str(r.search)] for r in found["shop"] if r.any_right == 0]
    with st.expander(f"The {len(nothing)} searches where no right product was among the first ten"):
        st.caption("This is Lena's work list. Look at one of them under “Compare the two helpers”.")
        st.markdown("\n".join(f"- {plain(text)}" for text in nothing))


def compare(conn, shop: Shop):
    st.markdown("The same search, three times. Names and numbers are good for **words**, other expressions for **meaning**.")
    with st.container(horizontal=True):
        for example in ("pouffe", "garbage can", "nettie bar set", "mini heater"):
            st.button(example, key=f"compare {example}", on_click=lambda text=example: st.session_state.update(compare=text))
    text = st.text_input("Search for", key="compare", max_chars=LONGEST, placeholder="Type anything").strip()
    if not text:
        return
    ways = {"👓 Words": by_words(conn, text, 8)}
    if shop.model:
        ways |= {"🧠 Meaning": by_meaning(conn, shop.model, text, 8), "🤝 Both together": together(conn, shop.model, text, 8)}
    for column, (title, answer) in zip(st.columns(len(ways)), ways.items()):
        with column.container(border=True):
            st.markdown(f"**{title}**")
            st.markdown("\n".join(f"{n}. {nice(hit.name[:70])}" for n, hit in enumerate(answer.hits, 1)) or "*Nothing found*")


def what_they_typed(conn):
    typed = demo.searches(conn, st.session_state.visit)
    if not typed:
        st.info("Nobody has searched yet. Sign out, sign in as Clara, and look for something.")
        return
    without = [search for search in typed if search.picked is None]
    st.markdown(f"**{len(typed)} {'search' if len(typed) == 1 else 'searches'}** in your visit. In **{len(without)}**, the customer didn't choose a product. "
                "That is where a shop should look first.")
    st.dataframe([{"Customer typed": s.typed, "We corrected it to": s.corrected or "", "Words no product has": ", ".join(s.unknown),
                   "Chosen": f"place {s.picked}" if s.picked else "nothing"} for s in typed], hide_index=True, width="stretch")
    st.caption("You only see your own visit. No names are saved, and everything is deleted after a day.")


# --- The page -------------------------------------------------------------------------------------

def sign_out():
    for name in list(st.session_state):
        if name != "visit":
            del st.session_state[name]


st.set_page_config("Searchlight", "🔦", layout="wide")
try:
    pool, model, speller, suggestions, departments = start_up()
    with pool.connection() as conn:
        user = st.session_state.get("user")
        if not user:
            sign_in_page(conn)
        else:
            with st.sidebar:
                st.markdown(f"**{user.name}** · {ROLES[user.role][0]}")
                st.button("Sign out", on_click=sign_out, width="stretch")
            shop = Shop(conn, model, speller=speller)
            shop_page(conn, shop, suggestions, departments) if user.role == "customer" else quality_page(conn, shop)
except LookupError as problem:
    st.error(str(problem))
except (psycopg.OperationalError, PoolTimeout):
    # Never show the details: they can contain the address of the database.
    st.error("The database doesn't answer right now. Please try again in a minute.")
