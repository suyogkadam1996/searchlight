"""Search the shop.

    python scripts/search.py                                  ask again and again, leave with Enter
    python scripts/search.py laundry hamper                   one search
    python scripts/search.py sofa color:gray material:metal   with filters
    python scripts/search.py "?cof"                           suggestions for somebody who has typed "cof"
    python scripts/search.py --own                            all searches in data/own_searches.txt

    --compare   also shows words and meaning alone
    --judge     gives the best 30 products a second look (slower)
    --why       shows the points for each word
    --as-typed  doesn't correct typing mistakes
"""

import sys
from pathlib import Path

from _start import open_shop

from searchlight.filters import from_text
from searchlight.search import Answer, Hit, article_number, by_meaning, by_number, by_words

GREEN, BLUE, PINK, GREY, YELLOW, BOLD, END = (
    "\033[1;32m", "\033[1;34m", "\033[1;35m", "\033[90m", "\033[33m", "\033[1m", "\033[0m"
) if sys.stdout.isatty() else [""] * 7
SHOWN = 5
OWN = Path(__file__).resolve().parent.parent / "data/own_searches.txt"
OPTIONS = {option: option in sys.argv for option in ("--own", "--compare", "--judge", "--why", "--as-typed")}


def origin(hit: Hit) -> str:
    """'words 3, meaning 1': the place on each of the two lists."""
    before = f"before {hit.before}, " if hit.before else ""
    return before + ", ".join(
        f"{way} {hit.places[way]}" if way in hit.places else f"{way} -" for way in ("words", "meaning"))


def show_list(title: str, color: str, answer: Answer) -> None:
    print(f"{color}{title}{END}")
    if answer.corrected:
        print(f'{YELLOW}     Showing results for "{answer.corrected}".{END}')
    if answer.unknown:
        print(f"{YELLOW}     In no product at all: {', '.join(answer.unknown)}{END}")
    if not answer.hits:
        print(f"{YELLOW}     Nothing found.{END}")
    for place, hit in enumerate(answer.hits, 1):
        extra = f" · {origin(hit)}" if hit.places else ""
        print(f"{place:>3}. {color}{hit.name:.62}{END}  {GREY}{hit.kind:.28} · {article_number(hit.id)}{extra}{END}")
        if OPTIONS["--why"] and hit.why:
            points = " + ".join(f"{word} {p:.1f}" for word, p in sorted(hit.why.items(), key=lambda w: -w[1]))
            print(f"     {GREY}{hit.score:.1f} points = {points}{END}")


def show(typed: str) -> None:
    if typed.startswith("?"):
        found = shop.suggest(typed[1:])
        print(f"{PINK}SUGGESTIONS{END}")
        for text, number in found:
            print(f"     {text}  {GREY}{number:,}{END}")
        print() if found else print(f"{YELLOW}     No suggestion.{END}\n")
        return
    text, chosen, unknown = from_text(shop.conn, typed)
    if unknown:
        print(f"{YELLOW}This filter doesn't exist: {', '.join(unknown)}{END}")
    answer = shop.search(text, SHOWN, chosen, as_typed=OPTIONS["--as-typed"])
    if by_number(shop.conn, text) is not None:
        show_list("ARTICLE NUMBER", PINK, answer)
        print()
        return
    only = f", only {' and '.join(' or '.join(values) for values in chosen.values())}" if chosen else ""
    show_list(("RESULTS" if shop.model else "RESULTS, ONLY BY WORDS") + only, PINK, answer)
    wanted = answer.corrected or text
    if (OPTIONS["--compare"] or OPTIONS["--why"]) and shop.model:
        show_list("only by words", GREEN, by_words(shop.conn, wanted, SHOWN))
    if OPTIONS["--compare"] and shop.model:
        show_list("only by meaning", BLUE, by_meaning(shop.conn, shop.model, wanted, SHOWN))
    if answer.products:
        print(f"{BOLD}FILTERS{END} {GREY}(numbers: among the best {len(answer.products)}){END}")
        for facet, values in shop.filters(answer).items():
            if facet not in ("department", "kind"):
                print(f"     {facet:<9}{GREY}{', '.join(f'{value} {number}' for value, number in values)}{END}")
    print()


arguments = [a for a in sys.argv[1:] if a not in OPTIONS]
shop = open_shop(judge=OPTIONS["--judge"])
if not shop.model:
    print(f"{YELLOW}Only by words, because the meanings aren't complete. Type: python scripts/build_meanings.py{END}\n")
if OPTIONS["--own"]:
    for line in filter(None, OWN.read_text().splitlines()):
        print(f"{BOLD}=== {line}{END}")
        show(line)
elif arguments:
    show(" ".join(f'{a.split(":")[0]}:"{a.split(":", 1)[1]}"' if ":" in a and " " in a else a for a in arguments))
else:
    print("Type what you are looking for. Only Enter = stop.")
    print(f"{GREY}With filters: sofa color:gray material:metal     Suggestions: ?cof{END}\n")
    try:
        while typed := input("Search: ").strip():
            if typed.startswith(("python ", "bash ", "git ", "cd ")):
                print(f"{YELLOW}This looks like a command, not a product. Press only Enter to leave the search, "
                      f"then paste it again.{END}\n")
                continue
            show(typed)
    except (EOFError, KeyboardInterrupt):
        print()
