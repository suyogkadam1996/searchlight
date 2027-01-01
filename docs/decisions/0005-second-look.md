# ADR 0005: A second look at the best results

**Status:** rejected after the final exam · **Date:** 2027-01-01

## Context

For "sofa cushions", words find sofas with cushions: both words fit, but it is the wrong product. Meaning
compares two lists of numbers that were made separately. Nobody reads the search and the product together.

## Decision

1. **A small judge reads the search and one product together** (a cross-encoder) and gives points. It runs on our own computer.
2. **Only the best 30 products get a second look.** The judge is far too slow for the whole catalogue. It can
   improve the order, but it can't find anything new.
3. **The rule, written down before the run:** the second look is only switched on if it is better than both
   together by more than its margin, and a search still takes less than a second. `scripts/try_second_look.py`
   compares two judges, two texts, and "the judge decides" with "half and half". If several pass, the
   quickest one wins, unless a slower one is better by more than its margin.

## Results, practice half

Order (NDCG at 10), searches with at least one right product, and the time of the judge for one search on a
small free computer. Without a judge: 76.5 and 88.2.

| Judge | Reads | How | order | change | at least one | time |
|---|---|---|---|---|---|---|
| MiniLM-L-6 (80 MB) | name, kind | decides alone | 76.7 | +0.2 ± 2.0 | 84.2 | 260 ms |
| MiniLM-L-6 | name, kind | half and half | 77.5 | +1.0 ± 1.2 | 86.2 | 260 ms |
| MiniLM-L-6 | + description | decides alone | 76.7 | +0.2 ± 1.6 | 88.2 | 799 ms |
| MiniLM-L-6 | + description | half and half | 77.3 | +0.8 ± 1.0 | 87.7 | 799 ms |
| Jina turbo (150 MB) | name, kind | decides alone | 77.1 | +0.6 ± 1.8 | 85.2 | 338 ms |
| **Jina turbo** | **name, kind** | **half and half** | **78.2** | **+1.7 ± 1.3** | **85.7** | **338 ms** |
| Jina turbo | + description | decides alone | 76.4 | -0.1 ± 1.6 | 87.7 | 1022 ms |
| Jina turbo | + description | half and half | 78.0 | +1.5 ± 1.0 | 89.2 | 1022 ms |

**One version passes our rule, and we still leave it off.** The rule was not good enough: it didn't say what
to do with the best of eight tries, which can win by luck, and it forgot "at least one right product", which
falls from 88.2 to 85.7. Changing a rule after seeing the results is dangerous, so this version gets a fair
chance: it is tested once more, alone, with the secret searches of the final exam. Written down now: it is
switched on if there the order is better by more than its margin and "at least one" is not lower.

**Final exam, 240 new searches:** order +1.0 ± 1.1, at least one 90.3 as before, 422 ms instead of 92. The
gain is within the margin, so the judge stays off. On the practice searches it had been +1.7 ± 1.3: part of
that was luck, as the best of eight tries.

## Why it may fail

The judges learned mostly from questions to a web search engine, where the answers are sentences. Product searches
are a few words without a sentence. It may be good at "what is a nightstand?" and bad at "nettie 5 pc bar set".

## Alternative

A large AI model (such as Claude or GPT) could be the judge. It understands more, but every search would cost
money, wait for another company, and send the customer's words there.
