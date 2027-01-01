"""Search the shop.

    python scripts/search.py                       ask again and again, leave with Enter
    python scripts/search.py laundry hamper        one search
    python scripts/search.py --own                 all searches in data/own_searches.txt
    add --compare to see words and meaning alone, next to both together
    add --judge to give the best 30 products a second look (slower)
    add --why to see the points for each word
"""

import sys
from pathlib import Path

from _start import connect_to_shop, load_judge, load_model

from searchlight import meaning
from searchlight.search import Answer, Hit, article_number, by_meaning, by_number, by_words, search

GREEN, BLUE, PINK, GREY, YELLOW, BOLD, END = (
    "\033[1;32m", "\033[1;34m", "\033[1;35m", "\033[90m", "\033[33m", "\033[1m", "\033[0m"
) if sys.stdout.isatty() else [""] * 7
SHOWN = 5
OWN = Path(__file__).resolve().parent.parent / "data/own_searches.txt"


def origin(hit: Hit) -> str:
    """'words 3, meaning 1': the place on each of the two lists."""
    before = f"before {hit.before}, " if hit.before else ""
    return before + ", ".join(f"{way} {hit.places[way]}" if way in hit.places else f"{way} -" for way in ("words", "meaning"))


def show_list(title: str, color: str, answer: Answer) -> None:
    print(f"{color}{title}{END}")
    if answer.unknown:
        print(f"{YELLOW}     In no product at all: {', '.join(answer.unknown)}{END}")
    if not answer.hits:
        print(f"{YELLOW}     Nothing found.{END}")
    for place, hit in enumerate(answer.hits, 1):
        extra = f" · {origin(hit)}" if hit.places else ""
        print(f"{place:>3}. {color}{hit.name:.62}{END}  {GREY}{hit.kind:.28} · {article_number(hit.id)}{extra}{END}")
        if why and hit.why:
            points = " + ".join(f"{word} {p:.1f}" for word, p in sorted(hit.why.items(), key=lambda w: -w[1]))
            print(f"     {GREY}{hit.score:.1f} points = {points}{END}")


def show(text: str) -> None:
    title = "BY WORDS" if not model else "BOTH, AND A SECOND LOOK" if judge else "BOTH TOGETHER"
    if by_number(conn, text) is not None:
        title = "ARTICLE NUMBER"
    show_list(title, PINK, search(conn, model, text, SHOWN, judge))
    if compare and judge and title != "ARTICLE NUMBER":
        show_list("both together, without the second look", PINK, search(conn, model, text, SHOWN))
    if (compare or why) and title != "ARTICLE NUMBER" and model:
        show_list("only by words", GREEN, by_words(conn, text, SHOWN))
        if compare:
            show_list("only by meaning", BLUE, by_meaning(conn, model, text, SHOWN))
    print()


arguments = [a for a in sys.argv[1:] if not a.startswith("--")]
why, compare = "--why" in sys.argv, "--compare" in sys.argv
conn = connect_to_shop()
model = load_model() if meaning.ready(conn) else None
if not model:
    print(f"{YELLOW}Only by words, because the meanings aren't complete. Type: python scripts/build_meanings.py{END}\n")
judge = load_judge() if "--judge" in sys.argv and model else None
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
            if text.startswith(("python ", "bash ", "git ", "cd ")):
                print(f"{YELLOW}This looks like a command, not a product. Press only Enter to leave the search, "
                      f"then paste it again.{END}\n")
                continue
            show(text)
    except (EOFError, KeyboardInterrupt):
        print()
