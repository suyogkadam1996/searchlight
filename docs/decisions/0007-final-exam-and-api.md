# ADR 0007: The final exam, and a door for other programs

**Status:** accepted; everything above "Result" was written before the exam · **Date:** 2027-01-01

## The final exam

The 240 practice searches helped us to choose: the hint, the way to put two lists together, the judge. So our
search has adapted to them a little. Only searches it has never seen can tell how good it really is.

1. **Once.** `scripts/final_exam.py` saves the result and refuses to run a second time. We publish it as it is.
2. **Four ways:** simple, by words, the shop, and the shop with the judge. For the judge, only the one version
   that won on the practice searches.
3. **The goals** come from the customer brief and were set after Part 1, before anything else was built:
   the shop at least 5 points better in the order than words, and by more than the margin; at least 90 of 100
   searches with a right product; article numbers always exact; 95 of 100 searches under one second.
4. **The judge** is switched on only if the order gets better by more than the margin, not fewer searches show
   a right product, and it stays under one second.
5. **All settings are saved with the result.** A test on GitHub fails if somebody changes one of them later,
   because then the published marks would belong to another search.

**What we expect:** the first goal may be missed. On the practice searches, the shop was 3.9 points better,
not 5. And the secret half is probably easier for the search by words, because the 98 searches we had read
before the split, most of them too hard for a simple search, are all in the practice half (ADR 0002).

### Result

| | order | right ones | at least one | known only | time |
|---|---|---|---|---|---|
| Simple | 37.6 | 50.1 | 79.5 | 49.7 | 21 ms |
| By words (BM25) | 75.3 | 71.5 | 89.2 | 85.2 | 30 ms |
| **The shop** | **79.8** | **72.4** | **90.3** | **87.2** | **92 ms** |
| The shop, with the judge | 80.8 | 71.4 | 90.3 | 86.6 | 422 ms |

- **Goal 1 missed, narrowly:** 4.5 ± 1.7 instead of 5. The gain is real, and close to the 3.9 of the practice
  searches, so we had not fooled ourselves while practising.
- **Goal 2 reached, narrowly:** 90.3. But words alone already had 89.2, and the difference (1.1 ± 2.7) may be
  luck. What we surely gained is the better order.
- Clearly better in 48 searches, clearly worse in 14, about the same in 177.
- **Where it lost:** "regner power loom red" and "antique brass faucet" showed a right product by words, and none
  in the shop. Names and exact properties are still the weak side of the meaning.

## The door for other programs (API)

Other systems need the search too: an app, a support chat, a program that matches job ads. They ask a web
address (`scripts/api.py`) and get the answer as data.

- **It can only read.** There is no way to change a product through it.
- **Wrong questions get a clear no,** for example an unknown color or a text of more than 200 letters.
- **It says when it is weaker:** `by_meaning: false` if the model is missing.
- **It is only open on the own computer.** Online, a login and a limit per customer belong in front of it.

## Trade-offs

- After this exam, the secret half is no secret any more. The next big change needs new searches.
- One computer with two processor cores answers about 20 to 30 searches a second. More customers need more
  computers, each with the same data. Searching doesn't change anything, so that is simple.
