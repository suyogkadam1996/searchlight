# ADR 0006: Typing mistakes, suggestions and filters

**Status:** accepted · **Date:** 2027-01-01

## Typing mistakes

1. **The dictionary is the catalogue.** An ordinary dictionary would "correct" brands and product names.
2. **Only words that no product has are corrected,** to a similar word that at least 20 products use. Up to
   seven letters, one mistake is allowed; from eight letters, two. A forgotten space is found too.
3. **We say what we did** ("Showing results for light bulb"), and the customer can insist on the typed words.

In the 240 practice searches, 10 were corrected, 8 of them rightly. Wrong: "dorel" (a brand) became "dowel",
and "tressler" (a product name) became "trestle". We also tried to correct words that exist but are very
rare. This repaired "tabel", but turned the name "meade" into "made", so we left it out.

## Suggestions while typing

A real shop suggests what many customers have typed. We have no customers, so the suggestions come from the
ends of product names ("solid wood platform bed" is a "platform bed"), and from the kinds of products.

## Filters

1. **Few, simple groups.** The catalogue has 4,686 different colors. We sort them into 15. Faux leather is a
   group of its own, so nobody is misled.
2. **Filters work before the best products are chosen.** The other way round, "gray sofa" could end with three
   results although the shop has hundreds. With an HNSW index, this is a well-known difficulty. We compare all
   products anyway (ADR 0003), so it costs us nothing.
3. **Two colors mean "or", color and material mean "and".**
4. **The numbers next to the filters count the best products of both lists,** up to 200, not the whole shop. A
   search by meaning has no natural end: everything is a little similar.

## Trade-offs

- A product whose color nobody filled in disappears with the color filter: 28,240 of 42,994 have one. For
  material it is 38,670, for style 26,782.
- "Metal" can mean the legs of a wooden table.
- A new brand that isn't in the catalogue yet may be "corrected" to something else.
- There is no filter for the price, because the data has no prices.

## When to change our mind

With real customers, what they typed first and what they typed next is a better teacher for corrections and
suggestions than the catalogue.
