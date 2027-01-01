# Searchlight

Product search for an online shop, by words and by meaning, with measured quality. Customers often use other words than the shop does; Searchlight is built to find the right products anyway.

Built for **OakRoom Furniture**, a fictional shop. The 42,994 products and 480 example searches are real and come from [WANDS](https://github.com/wayfair/WANDS) by Wayfair.

> **In development.** Searching by words works. Next: measuring the quality, then searching by meaning.

## What it does today

- **Searches 42,994 products by words** in a few milliseconds, with BM25, built by hand.
- **Explains every result:** each word with its points.
- **Finds exactly one product** for an article number such as `OR-09969`.
- **Names words that no product has,** so nobody wonders why nothing fits.
- **Shows what the shop sells,** department by department.

## Run it yourself

You need Python 3.12 and a PostgreSQL database, with its address in `DATABASE_URL`.

```bash
pip install -r requirements.txt
python scripts/setup_database.py     # downloads the catalogue (90 MB) and builds the index
python scripts/shop.py               # what does the shop sell?
python scripts/search.py             # search
```

In Google Cloud Shell, `bash scripts/cloud_shell.sh` sets up everything, including the database.

## Repository layout

| Folder | What is inside |
|---|---|
| `searchlight/` | The program: words, catalogue, index, search |
| `scripts/` | Commands to set up, look around and search |
| `db/` | The tables |
| `tests/` | Automatic tests with a tiny made-up shop |
| `docs/` | [Customer brief](docs/customer-brief.md) and [decisions](docs/decisions/) |

## Data

The catalogue is not part of this repository; the setup downloads one exact version. WANDS is published under the MIT licence: Chen, Liu, Liu, Sun, Baltrunas and Schroeder, *WANDS: Dataset for Product Search Relevance Assessment*, ECIR 2022.
