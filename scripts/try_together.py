"""What is the best way to make one list out of two?

    python scripts/try_together.py

Tries some on the practice half. Changes nothing. About a minute.
"""

from _start import connect_to_shop, load_model, need_meanings

from searchlight import exam
from searchlight.search import by_meaning, by_words
from searchlight.together import CALM, DEPTH, add_up, add_up_scores

conn = connect_to_shop()
need_meanings(conn)
model = load_model()
asked = exam.questions(conn)
# Each way is asked only once; the tries only put the lists together differently.
lists = {question.text: {
    "words": [(hit.id, hit.score) for hit in by_words(conn, question.text, 200).hits],
    "meaning": [(hit.id, hit.score) for hit in by_meaning(conn, model, question.text, 200).hits],
} for question in asked}


def places(depth=DEPTH, calm=CALM, words=1.0, meaning=1.0):
    return lambda found: add_up({way: [product for product, _ in hits[:depth]] for way, hits in found.items()},
                                calm, {"words": words, "meaning": meaning})


def scores(words, meaning, depth=DEPTH):
    return lambda found: add_up_scores({way: hits[:depth] for way, hits in found.items()},
                                       {"words": words, "meaning": meaning})


def measure(method) -> list[exam.Result]:
    return exam.measure(asked, lambda text: [product for product, _ in method(lists[text])][:exam.DEEP])


TRIES = {
    "places (as it is now)": places(),
    "places, calm 10": places(calm=10),
    "places, 50 products from each": places(depth=50),
    "places, 200 products from each": places(depth=200),
    "places, words count double": places(words=2),
    "places, meaning counts double": places(meaning=2),
    "scores, both the same": scores(1, 1),
    "scores, words 40%, meaning 60%": scores(0.4, 0.6),
    "scores, words 60%, meaning 40%": scores(0.6, 0.4),
}
now = measure(TRIES["places (as it is now)"])
print(f"{'':<34}{'order':>7}{'right ones':>12}{'at least one':>14}{'known only':>12}   compared with now")
for title, method in TRIES.items():
    results = measure(method)
    cells = [exam.average([getattr(r, what) for r in results]).value
             for what in ("order", "found", "any_right", "order_known")]
    change = exam.difference(results, now)
    verdict = "" if "now" in title else f"{change.value:+.1f} ±{change.margin:.1f}"
    print(f"{title:<34}" + "".join(f"{c:>{w}.1f}" for c, w in zip(cells, (7, 12, 14, 12))) + f"   {verdict}", flush=True)
