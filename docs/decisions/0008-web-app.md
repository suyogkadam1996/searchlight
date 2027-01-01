# ADR 0008: A public demo on free servers

**Status:** accepted · **Date:** 2027-01-01

## Decision

1. **Streamlit Community Cloud runs the page, Neon the database.** Both have a free plan.
2. **The finished shop is copied, not built online.** Turning 42,994 products into numbers took about 20
   minutes on our computer. `scripts/copy_online.py` copies the result (about 130 MB) in a few minutes. Each
   table arrives completely or not at all, and after an interruption the finished ones are skipped.
3. **Two people, two pages.** Clara only sees a shop. Lena sees the marks, compares words and meaning, and
   reads what was typed. Nobody switches roles inside the app.
4. **The suggestions go to the browser once** (2,069 short texts), so they appear at every letter without
   asking the server.
5. **Little is saved about visitors:** what was typed, under a random number, for one day. Every visitor sees
   only the own visit.
6. **Texts from products and visitors are shown as plain text,** never as formatting or links.

## Trade-offs

- After a long sleep, the first visitor waits a minute or two: the page, the database and the model start.
- A search is slower than in the exam, because page and database are on different computers.
- The password of the demo is public, so anybody can sign in as Lena. She can only look.
- Streamlit's search box writes "Add: ..." in front of new words. We can't change this text.
