# Customer brief: the search box of OakRoom's online shop

OakRoom Furniture is a fictional shop. The products are real: 42,994 articles from
[WANDS](https://github.com/wayfair/WANDS), a public collection by the online shop Wayfair.

## The customer

Clara runs a small hotel and buys everything for it online. Tom sells by phone. Lena looks after the
online shop.

## The problem

1. **Customers use other words than the shop.** Clara types "bed for my puppy". The shop sells dog beds,
   but the search shows a garden statue of a girl with a puppy.
2. **Nobody sees the lost sales.** A customer who finds nothing leaves without a word.
3. **Lena repairs the search by hand.** She keeps a list of word pairs: couch = sofa. The list is never
   complete, and a new pair can spoil another search.
4. **Nobody knows how good the search is.** After each change, Lena tries five searches and hopes.

## What they asked for

One search box that finds products by their words and by their meaning. An article number must give
exactly that article. Lena wants to see which searches go wrong, and a number for the quality.

## How we measure success

The collection also holds 480 real searches, with marks by people: which products fit exactly, partly, or
not at all. They are our exam. The targets follow after the first measurement, when we know how well
searching by words alone does.

| Goal | Target |
|---|---|
| Right products among the first 10 | set after the first measurement |
| Better than searching by words alone | on searches that were not used while building |
| Article number typed | always exactly this article |
| Time per search | under 1 second |

## Limits

- Free services only.
- The catalogue has no prices, no stock and no pictures, and its texts are in English.

## Not included

Ordering, payment, customer accounts, and searching with a photo.
