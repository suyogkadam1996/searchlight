# ADR 0004: One list out of two

**Status:** accepted · **Date:** 2027-01-01

## Context

Searching by words and by meaning are about equally good, but they fail on different searches. Customers
shouldn't have to choose. The problem: words give points (24.1), meaning gives a similarity (0.78), and the
two can't be added.

## Decision

1. **Count places, not scores** (reciprocal rank fusion). Each way names its best 100 products, and place
   *n* gives 1 / (60 + *n*) points. A product that both ways find moves up.
2. **Both ways count the same, and the 60 stays as in the first paper about this method,** unless our own
   measurement shows something clearly better. `scripts/try_together.py` compares nine ways, also one that
   adds stretched scores. Rule, written down before the run: we only change if the gain is bigger than its
   margin.
3. **Article numbers come first.** They never reach either way.
4. **Without the model, the shop searches by words only.** A worse result is better than none.

## Results, practice half

| | order | right ones | at least one | known only |
|---|---|---|---|---|
| By words | 72.1 | 62.3 | 85.2 | 80.2 |
| By meaning | 72.9 | 57.7 | 82.8 | 81.2 |
| **Both together** | **76.5** | **63.9** | **88.2** | **82.3** |

The order is 4.4 ± 2.0 better than words alone, and 3.6 ± 2.0 better than meaning alone. Compared with words,
57 searches are clearly better, 23 clearly worse, 160 about the same. One search takes 94 ms in the middle
and 234 ms at most on a small free computer.

Eight other ways to put the lists together changed the order by -0.8 to +0.3, all within their margins. By our
rule, nothing changes. It matters that both take part, not how exactly they are added up.

**Worse now:** "oriental vanity" (100 to 44) and "pedistole sink" (30 to 0). If words were already right, the
second opinion can only disturb.

## What we learned from a weak partner

Before the run with the real model, we tried a much simpler meaning model (a statistical one, trained on the
catalogue: 61 points for the order, words have 72). Together they had 71.6: no gain at all. Counting places
trusts both ways the same, so a weak partner pulls the good one down. Teamwork only helps if both are good.

## Consequences

**Trade-offs**
- A search does the work twice, and waits for both.
- A product that only one way finds, even on place 1, can end up behind one that both find on place 20.
- Nobody sees any more how sure each way was: first by far and first by a hair count the same.

## When to change our mind

With clicks from real customers, a model can learn how much to trust each way for each kind of search.
