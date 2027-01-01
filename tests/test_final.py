import json
from pathlib import Path

import pytest

from searchlight import final
from searchlight.exam import Result

FILE = Path(__file__).resolve().parent.parent / "data/exam/final.json"


def results(*rows):
    return [Result(number, order, None, any_right, 0) for number, (order, any_right) in enumerate(rows)]


GOOD = {"words": results(*[(0.5, 0)] * 2, *[(0.7, 1)] * 18), "shop": results(*[(0.6, 1)] * 2, *[(0.8, 1)] * 18)}
QUICK = {"shop": [100.0] * 20}


def test_all_goals_reached():
    assert all(verdict.passed for verdict in final.verdicts(GOOD, QUICK, 100))


@pytest.mark.parametrize("which, found, times, numbers", [
    (0, {**GOOD, "shop": GOOD["words"]}, QUICK, 100),                                       # not better than words
    (0, {**GOOD, "shop": results(*[(0.54, 1)] * 2, *[(0.74, 1)] * 18)}, QUICK, 100),        # better, but not by 5
    (1, {**GOOD, "shop": results(*[(0.6, 0)] * 3, *[(0.8, 1)] * 17)}, QUICK, 100),          # 85 of 100
    (2, GOOD, QUICK, 99.5),
    (3, GOOD, {"shop": [100.0] * 18 + [2000.0] * 2}, 100),
])
def test_each_goal_can_fail(which, found, times, numbers):
    verdicts = final.verdicts(found, times, numbers)
    assert not verdicts[which].passed


def test_the_judge_needs_all_three():
    shop = results(*[(0.7, 1)] * 20)
    times = {"judge": [400.0] * 20}
    better, fewer = results(*[(0.75, 1)] * 20), results(*[(0.75, 1)] * 19, (0.75, 0))
    assert final.judge_gets_the_job({"shop": shop, "judge": better}, times).passed
    assert not final.judge_gets_the_job({"shop": shop, "judge": shop}, times).passed
    assert not final.judge_gets_the_job({"shop": shop, "judge": fewer}, times).passed
    assert not final.judge_gets_the_job({"shop": shop, "judge": better}, {"judge": [1500.0] * 20}).passed


def test_slow_looks_at_the_slowest_five_of_hundred():
    assert final.slow([float(number) for number in range(1, 101)]) == 96
    assert final.slow([7.0]) == 7


@pytest.mark.skipif(not FILE.exists(), reason="the final exam wasn't taken yet")
def test_the_published_marks_belong_to_this_search():
    """Somebody changed the search after the exam? Then the marks in the README are no longer true."""
    saved = json.loads(FILE.read_text())["settings"]
    assert saved == json.loads(json.dumps(final.settings()))
