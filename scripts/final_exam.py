"""The final exam with the 240 secret searches. It can be taken only once. About 5 minutes.

    python scripts/final_exam.py            take the exam, or show the result if it was taken already
    python scripts/final_exam.py --duel     where the shop wins and loses against searching by words
"""

import json
import random
import sys
import tempfile
import time
from dataclasses import asdict
from pathlib import Path

from _start import load_judge, need_meanings, open_shop

from searchlight import catalogue, exam, final
from searchlight.search import article_number, by_words, every_word
from searchlight.shop import Shop

FILE = Path(__file__).resolve().parent.parent / "data/exam/final.json"
WAYS = {"simple": "Simple: every word must be there", "words": "By words, with points (BM25)",
        "shop": "The shop: words and meaning", "judge": "The shop, with the judge"}
GREEN, RED, BOLD, GREY, END = (
    "\033[1;32m", "\033[1;31m", "\033[1m", "\033[90m", "\033[0m") if sys.stdout.isatty() else [""] * 5


def take() -> None:
    settings = final.settings()
    shop = open_shop()
    need_meanings(shop.conn)
    strict = Shop(shop.conn, shop.model, load_judge(), shop.speller)
    searches = {
        "simple": lambda text: every_word(shop.conn, text, exam.DEEP),
        "words": lambda text: by_words(shop.conn, text, exam.DEEP),
        "shop": lambda text: shop.search(text, exam.DEEP),
        "judge": lambda text: strict.search(text, exam.DEEP),
    }
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        try:
            for file, source in (("query.csv", exam.SEARCHES), ("label.csv", exam.MARKS)):
                catalogue.download(folder / file, *source)
        except (OSError, ValueError) as problem:
            sys.exit(f"The download failed: {problem}\nThe exam wasn't taken. Try again.")
        asked = exam.read(folder / "query.csv", folder / "label.csv", exam.HALVES["secret"])

    results, times, texts = {}, {}, {q.id: q.text for q in asked}
    for way, search in searches.items():
        search("warm up")  # the first search is always slow
        times[way] = []
        answers = {}
        for number, question in enumerate(asked, 1):
            start = time.perf_counter()
            answers[question.text] = [hit.id for hit in search(question.text).hits]
            times[way].append(round((time.perf_counter() - start) * 1000, 1))
            if sys.stdout.isatty():
                print(f"\r{WAYS[way]}: {number} of {len(asked)}", end=" " * 10, flush=True)
        results[way] = exam.measure(asked, answers.get)
    print("\r" + " " * 70, end="\r")

    some = random.Random(7).sample([n for n, in shop.conn.execute("SELECT id FROM products ORDER BY id")], 200)
    right = sum([hit.id for hit in shop.search(article_number(n)).hits] == [n] for n in some)

    text = json.dumps({
        "settings": settings,
        "article numbers right": right / len(some) * 100,
        "searches": texts,
        "times": times,
        "results": {way: [asdict(result) for result in found] for way, found in results.items()},
    }, indent=1) + "\n"
    # First beside it, then to its place: a half-written file would block the exam for ever.
    new = FILE.with_suffix(".new")
    new.write_text(text)
    new.replace(FILE)


def load() -> dict:
    data = json.loads(FILE.read_text())
    data["results"] = {way: [exam.Result(**result) for result in found] for way, found in data["results"].items()}
    return data


def show(data: dict) -> None:
    results, times = data["results"], data["times"]
    print(f"\n{BOLD}FINAL EXAM: {len(data['searches'])} secret searches. Every mark is out of 100.{END}\n")
    print(f"{'':<34}{'order':>10}{'right ones':>12}{'at least one':>14}{'known only':>12}{'time':>9}")
    for way, title in WAYS.items():
        marks = [exam.average([getattr(r, what) for r in results[way]])
                 for what in ("order", "found", "any_right", "order_known")]
        cells = "".join(f"{f'{m.value:.1f} ±{m.margin:.0f}':>{w}}" for m, w in zip(marks, (10, 12, 14, 12)))
        middle = sorted(times[way])[len(times[way]) // 2]
        print(f"{title:<34}{cells}{middle:>6.0f} ms")
    print(f"\n{BOLD}OUR GOALS{END} {GREY}(written down before the exam){END}")
    for verdict in final.verdicts(results, times, data["article numbers right"]):
        line(verdict)
    print(f"\n{BOLD}THE JUDGE{END}")
    line(final.judge_gets_the_job(results, times))
    print("\nWhere the shop wins and loses:  python scripts/final_exam.py --duel")


def line(verdict: final.Verdict) -> None:
    print(f"{GREEN + 'YES' if verdict.passed else RED + 'NO '}{END}  {verdict.question}  {GREY}{verdict.answer}{END}")


def duel(data: dict, number: int = 10) -> None:
    before = {r.search: r.order for r in data["results"]["words"]}
    pairs = [(r.order - before[r.search], before[r.search], r.order, data["searches"][str(r.search)])
             for r in data["results"]["shop"] if r.order is not None]
    better, worse = sum(p[0] > 0.1 for p in pairs), sum(p[0] < -0.1 for p in pairs)
    print(f"\nThe shop is clearly better in {better} searches, words in {worse}, "
          f"about the same in {len(pairs) - better - worse}.")
    for title, chosen in (("THE SHOP WINS", sorted(pairs, key=lambda p: (-p[0], p[3]))),
                          ("WORDS WIN", sorted(pairs, key=lambda p: (p[0], p[3])))):
        print(f"\n{BOLD}{title}{END}\n{'words':>7}{'shop':>7}   search")
        for _, first, second, text in chosen[:number]:
            print(f"{first * 100:>7.0f}{second * 100:>7.0f}   {text}")


if FILE.exists():
    print(f"{GREY}The exam was taken already. This is the saved result.{END}")
elif "--duel" in sys.argv:
    sys.exit("The exam wasn't taken yet. Type: python scripts/final_exam.py")
else:
    take()
duel(load()) if "--duel" in sys.argv else show(load())
