"""Does a second look help, and how is it done best?

    python scripts/try_second_look.py

Tries two judges, two texts and two ways to use their opinion, on the practice half. Changes nothing.
10 to 20 minutes, because the judges read 7,200 pairs of search and product for each try.
"""

import time

from _start import connect_to_shop, load_judge, load_model, need_meanings

from searchlight import exam
from searchlight.search import together
from searchlight.second_look import LOOKED_AT, half_and_half, new_order, texts_of

JUDGES = {
    "small judge": ("Xenova/ms-marco-MiniLM-L-6-v2", 80),
    "other judge": ("jinaai/jina-reranker-v1-turbo-en", 150),
}
TEXTS = {"name": "name and kind", "text": "with description"}

conn = connect_to_shop()
need_meanings(conn)
model = load_model()
asked = exam.questions(conn)
before = {q.text: [hit.id for hit in together(conn, model, q.text, exam.DEEP).hits] for q in asked}
now = exam.measure(asked, before.get)


def show(title: str, results: list[exam.Result], milliseconds: float | None = None) -> None:
    cells = [exam.average([getattr(r, what) for r in results]).value
             for what in ("order", "found", "any_right", "order_known")]
    change = exam.difference(results, now)
    verdict = f"{change.value:+.1f} ±{change.margin:.1f}" if milliseconds else ""
    print(f"{title:<46}" + "".join(f"{c:>{w}.1f}" for c, w in zip(cells, (7, 12, 14, 12)))
          + (f"{milliseconds:>8.0f} ms   {verdict}" if milliseconds else ""), flush=True)


print(f"{'':<46}{'order':>7}{'right ones':>12}{'at least one':>14}{'known only':>12}{'time':>11}   compared with now")
show("both together (as it is now)", now)
for name, (model_name, size) in JUDGES.items():
    judge = load_judge(model_name, size)
    for recipe, text_title in TEXTS.items():
        start, points = time.perf_counter(), {}
        for question, products in before.items():
            first = products[:LOOKED_AT]
            points[question] = judge.points(question, texts_of(conn, first, recipe)) if first else []
        taken = (time.perf_counter() - start) * 1000 / len(before)
        for how, title in ((new_order, "judge decides"), (half_and_half, "half and half")):
            answers = {question: how(products[:LOOKED_AT], points[question]) + products[LOOKED_AT:]
                       for question, products in before.items()}
            show(f"{name}, {text_title}, {title}", exam.measure(asked, answers.get), taken)
