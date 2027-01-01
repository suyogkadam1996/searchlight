"""Give our search a mark, with the practice half of the exam.

    python scripts/measure.py                               the marks for every way of searching
    python scripts/measure.py --worst                       the 15 searches with the worst marks
    python scripts/measure.py --look "enclosed shoe rack"   one search, with what people said
"""

import sys
from pathlib import Path

from _start import connect_to_shop

from searchlight import exam
from searchlight.search import by_words, every_word

# Every new way of searching gets a line here and must show that it is better.
WAYS = {
    "simple": ("Simple: every word must be there", every_word),
    "words": ("By words, with points (BM25)", by_words),
}
NEWEST = "words"
SAVED = Path(__file__).resolve().parent.parent / "data/exam/practice"

GREEN, RED, YELLOW, GREY, BOLD, END = (
    "\033[32m", "\033[31m", "\033[33m", "\033[90m", "\033[1m", "\033[0m") if sys.stdout.isatty() else [""] * 6

conn = connect_to_shop()
asked = exam.questions(conn)
if not asked:
    sys.exit("The exam isn't loaded yet. Type: python scripts/setup_database.py")


def ask(way: str) -> list[exam.Result]:
    search = WAYS[way][1]
    return exam.measure(asked, lambda text: [hit.id for hit in search(conn, text).hits])


def look(text: str) -> None:
    question = next((q for q in asked if q.text.lower() == text.lower()), None)
    if question is None:
        sys.exit(f'"{text}" is not one of the practice searches. See some: python scripts/measure.py --worst')
    signs = {exam.RIGHT: f"{GREEN}right    {END}", exam.PARTLY: f"{YELLOW}partly   {END}",
             exam.WRONG: f"{RED}wrong    {END}", None: f"{GREY}not known{END}"}
    hits = WAYS[NEWEST][1](conn, question.text).hits
    result = exam.judge(question, [hit.id for hit in hits])
    print(f"\n{BOLD}{question.text}{END}\n")
    for place, hit in enumerate(hits, 1):
        print(f"{place:>3}. {signs[question.marks.get(hit.id)]}  {hit.name:.70}")
    right = [product for product, mark in question.marks.items() if mark == exam.RIGHT]
    print(f"\nThe shop has {len(right)} right products for this search.")
    missed = [product for product in right if product not in {hit.id for hit in hits}][:5]
    if missed:
        print("Not shown, for example:")
        for name, in conn.execute("SELECT name FROM products WHERE id = ANY(%s) ORDER BY id", (missed,)):
            print(f"     {name:.75}")
    if result.order is not None:
        print(f"Mark for the order: {result.order * 100:.0f} of 100")


def worst(number: int = 15) -> None:
    texts = {q.id: q.text for q in asked}
    results = [r for r in ask(NEWEST) if r.any_right is not None]
    print(f"\n{'order':>6} {'right ones':>11}   search")
    for r in sorted(results, key=lambda r: (r.order, r.found, r.search))[:number]:
        print(f"{r.order * 100:>6.0f} {r.found * 100:>10.0f}%   {texts[r.search]}")
    print('\nLook at one:  python scripts/measure.py --look "..."')


def marks() -> None:
    print(f"\n{len(asked)} practice searches. Every mark is out of 100.\n")
    print(f"{'':<36}{'order':>12}{'right ones':>14}{'at least one':>15}{'not known':>12}")
    results = {}
    for way, (title, _) in WAYS.items():
        results[way] = ask(way)
        exam.save(results[way], SAVED / f"{way}.json")
        cells = [exam.average([getattr(r, what) for r in results[way]]) for what in ("order", "found", "any_right")]
        unmarked = 100 * sum(r.unmarked for r in results[way]) / (len(asked) * exam.FIRST)
        print(f"{title:<36}" + "".join(f"{f'{m.value:.1f} ±{m.margin:.0f}':>{w}}" for m, w in zip(cells, (12, 14, 15)))
              + f"{unmarked:>11.0f}%")
    print(f"""
order         are the best products on top? (NDCG at 10)
right ones    how many of the right products are among the first 10? (recall at 10)
at least one  searches with at least one right product among the first 10
not known     products among the first 10 that nobody has marked; they count as wrong
±             with other searches, the mark would probably be this much higher or lower""")
    ways = list(WAYS)
    for old, new in zip(ways, ways[1:]):
        change = exam.difference(results[new], results[old])
        verdict = "a real difference" if abs(change.value) > change.margin else "could be pure luck"
        print(f'\n{BOLD}"{new}" compared with "{old}": order {change.value:+.1f} ±{change.margin:.1f}, {verdict}{END}')


if "--look" in sys.argv:
    look(" ".join(sys.argv[sys.argv.index("--look") + 1:]).strip())
elif "--worst" in sys.argv:
    worst()
else:
    marks()
