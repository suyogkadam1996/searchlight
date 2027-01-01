# ADR 0003: Search by meaning, with a small model of our own

**Status:** accepted · **Date:** 2027-01-01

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
6. **Each product is described by its name, its kind and the first 300 letters of the description,** and the
   hint that the makers of the model suggest is put in front of each search (see the results).
7. **A fingerprint of text and model is stored with the numbers.** Only new or changed products are done
   again, and an interrupted run goes on where it stopped.

## Results, practice half

`scripts/try_meanings.py`, order (NDCG at 10) and right ones (recall at 10):

| Text | Hint | order | right ones | known only |
|---|---|---|---|---|
| name and kind | no | 70.8 | 52.1 | 78.5 |
| name and kind | yes | 71.5 | 53.8 | 79.4 |
| name, kind and description | no | 65.4 | 47.5 | 76.8 |
| **name, kind and description** | **yes** | **72.9** | **57.7** | **81.2** |
| *searching by words, for comparison* | | *72.1* | *62.3* | *80.2* |

The hint brings 7.4 ± 1.8 points, although the makers call it "not so necessary" in this version. On
average, meaning is now about as good as words. But they fail on different searches: words win with names
and brands ("nettie 5 pc bar set"), meaning wins with other words for the same thing ("boho bed frame").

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
