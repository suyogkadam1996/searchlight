"""Search the shop.

    python scripts/search.py                       ask again and again, leave with Enter
    python scripts/search.py laundry hamper        one search
    add --why to see the points for each word
"""

import sys
import time

from _start import connect_to_shop

from searchlight.search import article_number, search

GREEN, GREY, YELLOW, END = ("\033[1;32m", "\033[90m", "\033[33m", "\033[0m") if sys.stdout.isatty() else [""] * 4


def show(conn, text: str, why: bool) -> None:
    start = time.perf_counter()
    answer = search(conn, text)
    milliseconds = (time.perf_counter() - start) * 1000
    if answer.unknown:
        print(f"{YELLOW}In no product at all: {', '.join(answer.unknown)}{END}")
    if not answer.hits:
        print(f"{YELLOW}Nothing found.{END}\n")
        return
    if answer.found == 1:
        print(f"{GREY}1 product, in {milliseconds:.0f} ms:{END}")
    else:
        print(f"{GREY}{answer.found:,} products have at least one of the words. The best {len(answer.hits)}, "
              f"in {milliseconds:.0f} ms:{END}")
    for place, hit in enumerate(answer.hits, 1):
        print(f"{place:>3}. {GREEN}{hit.name:.75}{END}  {GREY}{hit.kind:.40} · {article_number(hit.id)}{END}")
        if why and hit.why:
            points = " + ".join(f"{word} {p:.1f}" for word, p in sorted(hit.why.items(), key=lambda w: -w[1]))
            print(f"     {GREY}{hit.score:.1f} points = {points}{END}")
    print()


arguments = [a for a in sys.argv[1:] if a != "--why"]
why = "--why" in sys.argv
conn = connect_to_shop()
if arguments:
    show(conn, " ".join(arguments), why)
else:
    print("Type what you are looking for. Only Enter = stop.\n")
    try:
        while text := input("Search: ").strip():
            show(conn, text, why)
    except (EOFError, KeyboardInterrupt):
        print()
