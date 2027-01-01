# ADR 0001: Search by words, with an index built by hand

**Status:** accepted · **Date:** 2027-01-01

## Context

Before searching by meaning, we need a good search by words. It is the best way to find names, sizes and
brands, and everything that comes later must prove that it is better. A test that needs every typed word
in the product's text found nothing for 122 of the 480 example searches.

## Decision

1. **BM25**, the formula behind most search engines. One matching word is enough; more words, rarer words
   and shorter texts give more points.
2. **PostgreSQL, with our own small index:** one row per word, with the list of its products and their
   points. PostgreSQL's built-in ranking doesn't know how rare a word is. OpenSearch does, but it is a
   second server with its own memory, for a catalogue of 43,000 products.
3. **The points are calculated when the index is built,** not while somebody waits.
4. **The name counts three times,** the kind of product twice, everything else once. This was common
   sense; [ADR 0002](0002-the-exam.md) measured it.
5. **"mattress : no" is left out.** The catalogue lists what a product does not have. Keeping the word
   would show beds without a mattress to somebody who wants a mattress.
6. **An article number (OR-00123) skips the search** and gives exactly this product.

## Consequences

**Good**
- Every result can be explained: each word with its points (`scripts/search.py --why`).
- The index takes about 31 MB and is built in under a minute. A search takes a few milliseconds.

**Trade-offs**
- A new product changes how rare each word is, so the whole index is built again. Fine once a night, not
  for a shop that changes every minute.
- Words are only compared as letters. "pouffe" finds nothing although the shop has over 200 ottomans, and
  "chair that is not black" also finds black chairs.
- There is nearly always some result, also when the shop doesn't sell the thing.

## When to change our mind

With millions of products, or changes every minute, a search server such as OpenSearch is the better
choice.
