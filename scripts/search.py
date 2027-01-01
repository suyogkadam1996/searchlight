"""Search the shop: by words and by meaning, next to each other.

    python scripts/search.py                       ask again and again, leave with Enter
    python scripts/search.py laundry hamper        one search
    python scripts/search.py --own                 all searches in data/own_searches.txt
    add --why to see the points for each word
"""

import sys
from pathlib import Path

from _start import connect_to_shop, load_model

from searchlight import meaning
from searchlight.search import article_number, by_meaning, by_number, by_words

GREEN, BLUE, GREY, YELLOW, BOLD, END = (
    "\033[1;32m", "\033[1;34m", "\033[90m", "\033[33m", "\033[1m", "\033[0m") if sys.stdout.isatty() else [""] * 6
SHOWN = 5
OWN = Path(__file__).resolve().parent.parent / "data/own_searches.txt"


def line(place: int, hit, color: str, extra: str = "") -> None:
    print(f"{place:>3}. {color}{hit.name:.68}{END}  {GREY}{hit.kind:.32} · {article_number(hit.id)}{extra}{END}")


def show(text: str) -> None:
    if (exact := by_number(conn, text)) is not None:
        print(f"{GREY}Article number:{END}" if exact.hits else f"{YELLOW}There is no such article number.{END}")
        for hit in exact.hits:
            line(1, hit, GREEN)
        print()
        return
    answer = by_words(conn, text, SHOWN)
    print(f"{GREEN}BY WORDS{END}")
    if answer.unknown:
        print(f"{YELLOW}     In no product at all: {', '.join(answer.unknown)}{END}")
    if not answer.hits:
        print(f"{YELLOW}     Nothing found.{END}")
    for place, hit in enumerate(answer.hits, 1):
        line(place, hit, GREEN)
        if why:
            points = " + ".join(f"{word} {p:.1f}" for word, p in sorted(hit.why.items(), key=lambda w: -w[1]))
            print(f"     {GREY}{hit.score:.1f} points = {points}{END}")
    if model:
        print(f"{BLUE}BY MEANING{END}")
        for place, hit in enumerate(by_meaning(conn, model, text, SHOWN).hits, 1):
            line(place, hit, BLUE, f" · {hit.score:.0%} similar")
    print()


arguments = [a for a in sys.argv[1:] if not a.startswith("--")]
why = "--why" in sys.argv
conn = connect_to_shop()
model = load_model() if meaning.ready(conn) else None
if not model:
    print(f"{YELLOW}Only by words, because the meanings aren't complete. Type: python scripts/build_meanings.py{END}\n")
if "--own" in sys.argv:
    for text in filter(None, OWN.read_text().splitlines()):
        print(f"{BOLD}=== {text}{END}")
        show(text)
elif arguments:
    show(" ".join(arguments))
else:
    print("Type what you are looking for. Only Enter = stop.\n")
    try:
        while text := input("Search: ").strip():
            show(text)
    except (EOFError, KeyboardInterrupt):
        print()
