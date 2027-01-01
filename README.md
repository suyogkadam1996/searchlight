# Searchlight

Product search for an online shop, by words and by meaning, with measured quality. Customers often use other words than the shop does; Searchlight is built to find the right products anyway.

Built for **OakRoom Furniture**, a fictional shop. The 42,994 products and 480 example searches are real and come from [WANDS](https://github.com/wayfair/WANDS) by Wayfair.

> **In development.** The search is complete. Next: a web app.

## What it does today

- **Searches 42,994 products by words** in a few milliseconds, with BM25, built by hand.
- **Searches by meaning,** with a small AI model that runs on the same computer. No search is sent to an AI company.
- **Puts both lists together,** so one way helps where the other fails. If the model is missing, searching by words goes on.
- **Corrects typing mistakes** ("ligth bulb"), says so, and lets the customer insist.
- **Filters** by color, material, style, kind and rating, with the number of products next to each.
- **Suggests while typing:** "cof" leads to "coffee table".
- **Explains every result by words:** each word with its points.
- **Finds exactly one product** for an article number such as `OR-09969`.
- **Names words that no product has,** so nobody wonders why nothing fits.
- **Shows what the shop sells,** department by department.
- **Answers other programs** through a small read-only API.

## Results so far

240 real searches, marked by people. Every mark is out of 100 and looks at the first ten products. Another 240 searches stay secret until the end.

| Way of searching | Best products on top (NDCG) | Right products found (recall) | At least one right product |
|---|---|---|---|
| Simple: every word must be there | 34.0 | 37.7 | 63.1 |
| By words, with points (BM25) | 72.1 | 62.3 | 85.2 |
| By meaning (BGE small) | 72.9 | 57.7 | 82.8 |
| **Both together** | **76.5** | **63.9** | **88.2** |

How we measure, and what the marks can't tell: [ADR 0002](docs/decisions/0002-the-exam.md).

## Run it yourself

You need Python 3.12 and a PostgreSQL database with pgvector 0.7 or newer, with its address in `DATABASE_URL`.

```bash
pip install -r requirements.txt
python scripts/setup_database.py     # downloads catalogue and exam (96 MB), builds the index
python scripts/build_meanings.py     # turns every product into numbers, 10 to 25 minutes, only once
python scripts/shop.py               # what does the shop sell?
python scripts/search.py             # search, for example: sofa color:gray material:leather
python scripts/measure.py            # how good is it?
python scripts/api.py                # the door for other programs, with a page to try it
```

In Google Cloud Shell, `bash scripts/cloud_shell.sh` sets up everything, including the database.

## Repository layout

| Folder | What is inside |
|---|---|
| `searchlight/` | The program: words, catalogue, index, meaning, together, second look, spelling, suggestions, filters, exam; `shop.py` brings it all together, `api.py` opens it for other programs |
| `scripts/` | Commands to set up, look around, search and measure |
| `db/` | The tables |
| `data/exam/` | The two halves of the exam, and the results |
| `tests/` | Automatic tests with a tiny made-up shop |
| `docs/` | [Customer brief](docs/customer-brief.md) and [decisions](docs/decisions/) |

## Data

The catalogue is not part of this repository; the setup downloads one exact version. WANDS is published under the MIT licence: Chen, Liu, Liu, Sun, Baltrunas and Schroeder, *WANDS: Dataset for Product Search Relevance Assessment*, ECIR 2022.
