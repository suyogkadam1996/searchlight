# ADR 0002: How we measure a search

**Status:** accepted · **Date:** 2027-01-01

## Context

Trying five searches and liking the results proves nothing. Every later step (meaning, both together, a
second look) costs time and memory and must show that it helps. WANDS contains 480 real searches, and
people marked which products are right, partly right or wrong for each.

## Decision

1. **Two halves, 240 searches each** (`data/exam/halves.json`). The practice half is used while building.
   The secret half is not even loaded into the database until the final exam.
2. **Three marks,** each for the first ten products:

   | Mark | Technical name | Question |
   |---|---|---|
   | order | NDCG at 10 | Are the best products on top? Right = 1, partly = 0.5, lower places count less |
   | right ones | recall at 10 | How many of the right products are there? If the shop has more than ten, ten are full marks |
   | at least one | success at 10 | Is there at least one right product? |

3. **A product that nobody marked counts as wrong,** and we publish how many there are.
4. **Every mark has a margin.** Two searches are compared on the same questions. If the margin is bigger
   than the difference, we call it luck.
5. **The results are saved without a date,** so the same search gives exactly the same file.

## Results, practice half

| | order | right ones | at least one | not known |
|---|---|---|---|---|
| Simple: every word must be there | 34.0 | 37.7 | 63.1 | 18% |
| By words, with points (BM25) | 72.1 | 62.3 | 85.2 | 14% |

BM25 is 38.2 ± 4.1 better in the order.

Other settings (`scripts/try_settings.py`), order compared with ours:

| Setting | Change |
|---|---|
| every field counts the same | -2.3 ± 1.2 |
| only the name | -2.8 ± 3.3 |
| the name counts 8 times | +0.7 ± 1.0 |
| without the description | -1.8 ± 2.0 |
| without the features | +0.9 ± 1.5 |
| repeating helps less (k1 = 0.6) | -1.5 ± 0.8 |
| repeating helps more (k1 = 2) | +0.9 ± 0.7 |
| long texts held back less (b = 0.5) | -0.1 ± 0.7 |

**We keep our settings.** One of eight tries is slightly better than its margin, by less than one point.
With eight tries, that can happen by luck. Turning screws doesn't help any more; the next gain must come
from understanding the meaning.

## Consequences

**Trade-offs**
- **The halves are not equally hard.** 98 searches had been read before the split, most of them because
  the simple search failed on them. All 98 are in the practice half. The secret half is therefore
  probably easier, so only compare marks from the same half.
- "Not known" hits a new kind of search hardest: it finds products that nobody thought of marking.
- 37 practice searches have no right product at all, only partly right ones. They count only for the order.
- Some marks are odd: for "enclosed shoe rack", an open rack is partly right, and one of them fully.
- "Partly right" is worth half. Another value would change all marks.

## When to change our mind

When the shop has its own customers, what they click and buy is better than marks by strangers.
