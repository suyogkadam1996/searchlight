# ADR 0005: A second look at the best results

**Status:** being tested, switched off in the shop · **Date:** 2027-01-01

## Context

For "sofa cushions", words find sofas with cushions: both words fit, but it is the wrong product. Meaning
compares two lists of numbers that were made separately. Nobody reads the search and the product together.

## Decision

1. **A small judge reads the search and one product together** (a cross-encoder, `ms-marco-MiniLM-L-6-v2`,
   80 MB, Apache 2.0) and gives points. It runs on our own computer.
2. **Only the best 30 products get a second look.** The judge is far too slow for the whole catalogue. It can
   improve the order, but it can't find anything new.
3. **The rule, written down before the run:** the second look is only switched on if it is better than both
   together by more than its margin, and a search still takes less than a second. `scripts/try_second_look.py`
   compares two judges, two texts, and "the judge decides" with "half and half". If several pass, the
   quickest one wins, unless a slower one is better by more than its margin.

## Why it may fail

The judge learned from questions to a web search engine, where the answers are sentences. Product searches
are a few words without a sentence. It may be good at "what is a nightstand?" and bad at "nettie 5 pc bar set".

## Alternative

A large AI model (such as Claude or GPT) could be the judge. It understands more, but every search would cost
money, wait for another company, and send the customer's words there.
