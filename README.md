# Searchlight

Product search for an online shop that understands what people mean, not only the words they type. It searches by words and by meaning at the same time, and its quality is measured.

Built for **OakRoom Furniture**, a fictional shop. The 42,994 products and 480 test searches are real and come from [WANDS](https://github.com/wayfair/WANDS) by Wayfair.

## Try it in 1 minute

**Live demo: https://searchlight-oakroom.streamlit.app** (after a quiet time, it needs a minute or two to wake up)

1. Click **Sign in as Clara** (customer) and try **bed for my puppy** or **pouffe**, or look at what the shop sells and type your own words.
2. Make a typing mistake, for example **ligth bulb**, and choose a filter on the left.
3. Click **This one!** next to the product you wanted.
4. **Sign out**, click **Sign in as Lena** (online shop), and see how good the search is and what was typed.

## What it does

- **Searches by words** with BM25, built by hand. Good for names, brands and sizes.
- **Searches by meaning** with a small AI model on the same computer. "garbage can" finds trash cans, "pouffe" finds poufs. No search is sent to an AI company.
- **Makes one list out of two.** If the model is missing, searching by words goes on.
- **Corrects typing mistakes,** says so, and lets the customer insist.
- **Suggests while typing,** and **filters** by color, material, style, kind and rating.
- **Measures itself:** 240 searches for practice, 240 secret ones for one final exam.
- **Answers other programs** through a small read-only API.

## How it works

![Process flow: a customer types, the search corrects, filters, asks two ways and makes one list; the shop looks at searches without a choice](docs/images/process-flow.png)

1. An article number gives exactly this product. Everything else goes on.
2. Typing mistakes are corrected, and the filters are applied before anything is chosen.
3. Two ways search at the same time: the same letters, and similar ideas. Each names its best 100.
4. A product on both lists moves up. The customer sees ten, and filters with numbers.
5. Searches without a choice show the shop what to improve. A change goes live only if the exam gets better.

## Architecture

![Architecture: people, interfaces, one search and its quality, AI models and data](docs/images/architecture.png)

Everything is in one PostgreSQL database: the word index, and the meanings as 384 numbers per product (pgvector). The only AI model in use is small and runs next to the program. Components, a step-by-step sequence and the security model are in [docs/architecture.md](docs/architecture.md).

## Results

240 real searches that the program had never seen, asked once. People marked the right products. Every mark is out of 100 and looks at the first ten products.

| Way of searching | Best products on top (NDCG) | Right products found (recall) | At least one right product |
|---|---|---|---|
| Simple: every word must be there | 37.6 | 50.1 | 79.5 |
| By words, with points (BM25) | 75.3 | 71.5 | 89.2 |
| **Searchlight: words and meaning** | **79.8** | **72.4** | **90.3** |

| Goal, written down before | Result | |
|---|---|---|
| At least 5 points better in the order than searching by words | +4.5 ± 1.7 | missed |
| At least 90 of 100 searches show a right product | 90.3 | reached |
| An article number gives exactly this article | 200 of 200 | reached |
| 95 of 100 searches take less than 1 second | 159 ms | reached |

How we measure, and what the marks can't tell: [ADR 0002](docs/decisions/0002-the-exam.md) and [ADR 0007](docs/decisions/0007-final-exam-and-api.md).

The gain is mostly in the order: right products stand higher. Words alone already show a right product in 89 of 100 searches.

## Key design decisions

- **Two ways instead of one.** They are about equally good, but fail on different searches. ([ADR 0004](docs/decisions/0004-both-together.md))
- **Only places count, not scores,** because points and similarities can't be added. ([ADR 0004](docs/decisions/0004-both-together.md))
- **All products are compared,** without a shortcut index: quick enough for 43,000, and none is missed. ([ADR 0003](docs/decisions/0003-search-by-meaning.md))
- **A popular second step was rejected.** A model that reads the best results again made the search four times slower, without a sure gain. ([ADR 0005](docs/decisions/0005-second-look.md))
- **The dictionary is the catalogue itself,** so that brands are not "corrected". ([ADR 0006](docs/decisions/0006-help-for-the-customer.md))
- **Goals and rules were written down before the final exam,** and a test guards the settings afterwards. ([ADR 0007](docs/decisions/0007-final-exam-and-api.md))

## Tech stack

Python 3.12 · PostgreSQL with pgvector · BGE small (fastembed, ONNX) · Streamlit · FastAPI · pytest · GitHub Actions

## Run it yourself

With Docker or any PostgreSQL that has pgvector 0.7 or newer, and its address in `DATABASE_URL`. No keys needed:

```bash
pip install -r requirements.txt
python scripts/setup_database.py     # downloads catalogue and exam (96 MB), builds the index
python scripts/build_meanings.py     # 10 to 25 minutes, only once
streamlit run ui/app.py
```

All commands, the measurements and the deployment: [docs/development.md](docs/development.md)

## Repository layout

```
searchlight/     the search, its helpers, the exam, the API
ui/              the web app
scripts/         command line: set up, search, measure, copy online
db/, data/       tables; the exam and its results
tests/           automatic tests with a tiny made-up shop and a real database
docs/            architecture, decisions, development guide, customer brief
```

## Limitations

- Names and brands that are not in the catalogue may be "corrected" to something else.
- There is always some result, also for things the shop doesn't sell. Prices and pictures are missing in the data.
- The marks were given by people for a research project, not by customers of this shop. About one in eight of the shown products has no mark and counts as wrong.
- English only.

## Data

The catalogue is not part of this repository; the setup downloads one exact version. WANDS is published under the MIT licence: Chen, Liu, Liu, Sun, Baltrunas and Schroeder, *WANDS: Dataset for Product Search Relevance Assessment*, ECIR 2022.
