# ADR 0003: Search by meaning, with a small model of our own

**Status:** accepted, marks to follow · **Date:** 2027-01-01

## Context

Customers use other words than the shop. "bed side table" gets 4 of 100 points when we search by words,
because the shop calls them nightstands. A list of word pairs, kept by hand, is never complete.

## Decision

1. **An embedding model turns every product and every search into 384 numbers.** Similar meanings get
   similar numbers. Products are done once, a search when it is typed.
2. **BGE small (`BAAI/bge-small-en-v1.5`), on our own computer,** through fastembed. It is 67 MB, free (MIT)
   and needs no graphics card. The alternative is the embedding service of an AI company: often better,
   but every search would leave the house, cost money, and fail when the service is down.
3. **It doesn't go through an AI gateway.** A gateway controls keys, costs and what is sent to AI
   companies. Here nothing is sent, and the model can't write an answer.
4. **The numbers are stored in the same PostgreSQL** (pgvector), two bytes per number.
5. **All products are compared, without a special index.** Indexes such as HNSW are quicker, but sometimes
   miss a product, and with 43,000 products the full comparison is quick enough.
6. **Two texts were prepared for each product:** name and kind, or also the first 300 letters of the
   description. `scripts/try_meanings.py` measures which one is better, with and without the hint that the
   makers of the model suggest for questions.
7. **A fingerprint of text and model is stored with the numbers.** Only new or changed products are done
   again, and an interrupted run goes on where it stopped.

## Measuring it fairly

A search by meaning finds products that nobody thought of marking, and they count as wrong. So we also
publish "known only": the same mark, but products without a mark are skipped. The truth is probably
between the two.

## Consequences

**Trade-offs**
- There is always a result, also for things the shop doesn't sell.
- Nobody can explain a result word by word; there is only a percentage.
- Model numbers, sizes and "not black" mean little to such a model. This is where words are better.
- The first search after a start waits about a second while the model is loaded.

## When to change our mind

With some hundred thousand products, the full comparison becomes too slow, and an HNSW index is worth its
small mistakes. With customers in several languages, we need a multilingual model.
