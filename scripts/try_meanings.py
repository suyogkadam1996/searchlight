"""Which text should describe a product, and does the hint in front of a question help?

    python scripts/try_meanings.py

Tries four combinations on the practice half. Changes nothing. About a minute. Needs
build_meanings.py --all first.
"""

from _start import connect_to_shop, load_model, need_meanings

from searchlight import exam, meaning
from searchlight.search import by_meaning

conn = connect_to_shop()
need_meanings(conn, *meaning.RECIPES)
asked = exam.questions(conn)
models = {"": load_model(hint=False), ", with hint": load_model()}


def measure(recipe: str, hint: str) -> list[exam.Result]:
    return exam.measure(asked, lambda text: [
        hit.id for hit in by_meaning(conn, models[hint], text, exam.DEEP, recipe).hits])


now = measure(meaning.RECIPE, ", with hint")
titles = {"name": "name and kind", "text": "name, kind and description"}
print(f"{'':<40}{'order':>7}{'right ones':>12}{'known only':>12}   compared with now")
for recipe, title in titles.items():
    for hint in models:
        results = measure(recipe, hint)
        order, found, known = (exam.average([getattr(r, what) for r in results]).value
                               for what in ("order", "found", "order_known"))
        change = exam.difference(results, now)
        verdict = "as it is now" if (recipe, hint) == (meaning.RECIPE, ", with hint") else f"{change.value:+.1f} ±{change.margin:.1f}"
        print(f"{title + hint:<40}{order:>7.1f}{found:>12.1f}{known:>12.1f}   {verdict}", flush=True)
