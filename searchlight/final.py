"""The final exam: 240 secret searches, asked once.

The questions and rules below were written down before anybody saw a secret search. The result is published
as it is. Whoever changes the search afterwards needs new questions: once seen, a secret is none any more.
"""

from dataclasses import dataclass

from searchlight import exam, filters, index, meaning, second_look, spelling, together, words
from searchlight.exam import Mark, Result, average, difference

GOAL_ORDER = 5.0       # the shop must be at least this much better than searching by words
GOAL_ANY_RIGHT = 90.0  # searches with at least one right product among the first ten
GOAL_TIME = 1000.0     # milliseconds for the slowest 5 of 100 searches


def settings() -> dict:
    """Everything that decides what is found. Saved with the result. A test fails if one of them is changed
    later, because then the published marks would belong to another search."""
    return {
        "bm25": [index.REPEAT, index.LENGTH, index.WEIGHTS],
        "small words": sorted(words.SMALL_WORDS),
        "meaning": [meaning.MODEL, meaning.RECIPE, meaning.BgeSmall.HINT],
        "together": [together.DEPTH, together.CALM, together.SAY],
        "spelling": [spelling.COMMON, spelling.PART_COMMON],
        "judge": [second_look.MODEL, second_look.LOOKED_AT],
        "exam": [exam.FIRST, {str(mark): worth for mark, worth in exam.WORTH.items()}],
        "filters": list(filters.FACETS),
    }


@dataclass(frozen=True)
class Verdict:
    question: str
    answer: str
    passed: bool


def _column(results: list[Result], what: str) -> Mark:
    return average([getattr(result, what) for result in results])


def slow(times: list[float]) -> float:
    """95 of 100 searches are at least this quick."""
    ordered = sorted(times)
    return ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]


def verdicts(results: dict[str, list[Result]], times: dict[str, list[float]], numbers_right: float) -> list[Verdict]:
    gain = difference(results["shop"], results["words"])
    any_right = _column(results["shop"], "any_right").value
    speed = slow(times["shop"])
    return [
        Verdict(f"Is the shop at least {GOAL_ORDER:.0f} points better than searching by words?",
                f"{gain.value:+.1f} ±{gain.margin:.1f}", gain.value >= GOAL_ORDER and gain.value > gain.margin),
        Verdict(f"Do at least {GOAL_ANY_RIGHT:.0f} of 100 searches show a right product?",
                f"{any_right:.1f}", any_right >= GOAL_ANY_RIGHT),
        Verdict("Does an article number always give exactly this article?",
                f"{numbers_right:.0f} of 100", numbers_right == 100),
        Verdict(f"Are 95 of 100 searches answered in less than {GOAL_TIME / 1000:.0f} second?",
                f"{speed:.0f} ms", speed < GOAL_TIME),
    ]


def judge_gets_the_job(results: dict[str, list[Result]], times: dict[str, list[float]]) -> Verdict:
    """The rule from ADR 0005: better in the order by more than the margin, not fewer searches with a right
    product, and still quick enough."""
    gain = difference(results["judge"], results["shop"])
    without, with_judge = (_column(results[way], "any_right").value for way in ("shop", "judge"))
    speed = slow(times["judge"])
    return Verdict("Does the judge get the job?",
                   f"order {gain.value:+.1f} ±{gain.margin:.1f}, at least one {without:.1f} -> {with_judge:.1f}, {speed:.0f} ms",
                   gain.value > gain.margin and with_judge >= without and speed < GOAL_TIME)
