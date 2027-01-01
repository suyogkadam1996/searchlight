"""Give our search a mark, with the practice half of the exam.

    python scripts/measure.py                               the marks for every way of searching
    python scripts/measure.py --duel                        where words win, and where meaning wins
    python scripts/measure.py --worst                       the 15 searches with the worst marks
    python scripts/measure.py --look "enclosed shoe rack"   one search, with what people said
"""

import sys
from functools import cache
from pathlib import Path

from _start import connect_to_shop, load_model, need_meanings

from searchlight import exam
from searchlight.search import by_meaning, by_words, every_word

# Every new way of searching gets a line here and must show that it is better.
WAYS = {
    "simple": ("Simple: every word must be there", lambda text, limit: every_word(conn, text, limit)),
    "words": ("By words, with points (BM25)", lambda text, limit: by_words(conn, text, limit)),
    "meaning": ("By meaning", lambda text, limit: by_meaning(conn, model, text, limit)),
}
NEWEST = "meaning"
SAVED = Path(__file__).resolve().parent.parent / "data/exam/practice"

GREEN, RED, YELLOW, GREY, BOLD, END = (
    "\033[32m", "\033[31m", "\033[33m", "\033[90m", "\033[1m", "\033[0m") if sys.stdout.isatty() else [""] * 6

conn = connect_to_shop()
need_meanings(conn)
model = load_model()
asked = exam.questions(conn)
if not asked:
    sys.exit("The exam isn't loaded yet. Type: python scripts/setup_database.py")


@cache
def ask(way: str) -> list[exam.Result]:
    search = WAYS[way][1]
    return exam.measure(asked, lambda text: [hit.id for hit in search(text, exam.DEEP).hits])


def look(text: str) -> None:
    question = next((q for q in asked if q.text.lower() == text.lower()), None)
    if question is None:
        sys.exit(f'"{text}" is not one of the practice searches. See some: python scripts/measure.py --worst')
    signs = {exam.RIGHT: f"{GREEN}right    {END}", exam.PARTLY: f"{YELLOW}partly   {END}",
             exam.WRONG: f"{RED}wrong    {END}", None: f"{GREY}not known{END}"}
    right = sum(mark == exam.RIGHT for mark in question.marks.values())
    print(f"\n{BOLD}{question.text}{END}   (the shop has {right} right products)")
    for way in ("words", "meaning"):
        title, search = WAYS[way]
        hits = search(question.text, exam.FIRST).hits
        order = exam.judge(question, [hit.id for hit in hits]).order
        print(f"\n{BOLD}{title}{END}" + (f": {order * 100:.0f} of 100" if order is not None else ""))
        for place, hit in enumerate(hits, 1):
            print(f"{place:>3}. {signs[question.marks.get(hit.id)]}  {hit.name:.70}")


def worst(number: int = 15) -> None:
    texts = {q.id: q.text for q in asked}
    results = [r for r in ask(NEWEST) if r.any_right is not None]
    print(f"\n{'order':>6} {'right ones':>11}   search")
    for r in sorted(results, key=lambda r: (r.order, r.found, r.search))[:number]:
        print(f"{r.order * 100:>6.0f} {r.found * 100:>10.0f}%   {texts[r.search]}")
    print('\nLook at one:  python scripts/measure.py --look "..."')


def duel(number: int = 8) -> None:
    texts = {q.id: q.text for q in asked}
    words = {r.search: r.order for r in ask("words")}
    pairs = [(r.order - words[r.search], words[r.search], r.order, texts[r.search])
             for r in ask("meaning") if r.order is not None]
    ahead, behind = (sum(sign * gap > 0.1 for gap, *_ in pairs) for sign in (1, -1))
    print(f"\n{len(pairs)} searches. Meaning is clearly better in {ahead}, words in {behind}, "
          f"about the same in {len(pairs) - ahead - behind}.")
    for title, chosen in (("MEANING WINS", sorted(pairs, key=lambda p: (-p[0], p[3]))),
                          ("WORDS WIN", sorted(pairs, key=lambda p: (p[0], p[3])))):
        print(f"\n{BOLD}{title}{END}\n{'words':>6}{'meaning':>9}   search")
        for _, before, after, text in chosen[:number]:
            print(f"{before * 100:>6.0f}{after * 100:>9.0f}   {text}")
    print('\nLook at one:  python scripts/measure.py --look "..."')


def marks() -> None:
    print(f"\n{len(asked)} practice searches. Every mark is out of 100.\n")
    print(f"{'':<34}{'order':>10}{'right ones':>12}{'at least one':>14}{'not known':>11}{'known only':>12}")
    for way, (title, _) in WAYS.items():
        results = ask(way)
        exam.save(results, SAVED / f"{way}.json")
        order, found, any_right, known = (
            f"{m.value:.1f} ±{m.margin:.0f}" for m in
            (exam.average([getattr(r, what) for r in results]) for what in ("order", "found", "any_right", "order_known")))
        unmarked = 100 * sum(r.unmarked for r in results) / (len(asked) * exam.FIRST)
        print(f"{title:<34}{order:>10}{found:>12}{any_right:>14}{unmarked:>10.0f}%{known:>12}")
    print(f"""
order         are the best products on top? (NDCG at 10)
right ones    how many of the right products are among the first 10? (recall at 10)
at least one  searches with at least one right product among the first 10
not known     products among the first 10 that nobody has marked; they count as wrong
known only    like "order", but products that nobody has marked are skipped
±             with other searches, the mark would probably be this much higher or lower
""")
    ways = list(WAYS)
    for old, new in zip(ways, ways[1:]):
        change = exam.difference(ask(new), ask(old))
        verdict = "a real difference" if abs(change.value) > change.margin else "could be pure luck"
        print(f'{BOLD}"{new}" compared with "{old}": order {change.value:+.1f} ±{change.margin:.1f}, {verdict}{END}')


if "--look" in sys.argv:
    look(" ".join(sys.argv[sys.argv.index("--look") + 1:]).strip())
elif "--worst" in sys.argv:
    worst()
elif "--duel" in sys.argv:
    duel()
else:
    marks()
