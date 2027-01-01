# Architecture

![Architecture: people, interfaces, one search and its quality, AI models and data](images/architecture.png)

The way of a search, from typing to choosing a product, is in the [process flow](images/process-flow.png).

## Components

| File | Job |
|---|---|
| `searchlight/shop.py` | The search box: all steps of a search in the right order. Used by the web app, the API and the command line |
| `searchlight/search.py` | By words, by meaning, both together, by article number |
| `searchlight/words.py`, `index.py` | Cuts texts into words; builds the word index with BM25 points |
| `searchlight/meaning.py` | Turns texts into 384 numbers; builds them for all products, and goes on after an interruption |
| `searchlight/together.py` | One list out of two |
| `searchlight/spelling.py`, `suggestions.py`, `filters.py` | Typing mistakes, suggestions while typing, filters with numbers |
| `searchlight/second_look.py` | A second model that reads the best results again. Tested, and not used |
| `searchlight/exam.py`, `final.py` | Marks, margins, the two halves; goals and rules of the final exam |
| `searchlight/catalogue.py` | Downloads and reads the catalogue |
| `searchlight/api.py` | The read-only API |
| `searchlight/demo.py`, `users.py`, `ui/app.py` | The web app: accounts, sign-in, pages |

## One search

```mermaid
sequenceDiagram
    participant C as Clara
    participant S as shop.py
    participant M as BGE small (local)
    participant D as PostgreSQL
    C->>S: "ligth bulb", only white
    S->>S: an article number? no
    S->>S: no product has "ligth", so "light bulb"
    S->>D: which products are white?
    D-->>S: 6,764 products
    S->>D: words: add up the points of "light" and "bulb", only white ones
    D-->>S: best 100
    S->>M: "light bulb"
    M-->>S: 384 numbers
    S->>D: meaning: the nearest products, only white ones
    D-->>S: best 100
    S->>S: one list: points for the places
    S->>D: count colors, materials, styles of these products
    S-->>C: ten products, the filters, "Showing results for light bulb"
```

## Security and privacy

| Danger | Protection |
|---|---|
| Typed text is run as a database command | All values are passed separately from the commands; `%` and `_` are treated as ordinary signs |
| Typed text or a product text changes the page | Shown as plain text, without formatting, links or pictures |
| Somebody changes products through the API | There are only reading addresses |
| Very long or very many questions | At most 200 letters and 50 results. A limit per visitor is missing |
| Searches reach an AI company | The model runs on our own server; nothing is sent |
| A visitor sees the searches of others | Saved under a random number per visit, shown only to this visit, deleted after a day |
| Passwords are stolen | Saved with scrypt and a random salt |
| An error shows the address of the database | The web app shows a general sentence instead |
| The downloaded catalogue was changed | Its fingerprint (SHA-256) must match |

## Data

| Table | Holds | Size |
|---|---|---|
| `products` | Name, kind, department, description, rating | 27 MB |
| `words` | One row per word: its products and their points | 31 MB |
| `meanings` | 384 numbers per product, two bytes each | 39 MB |
| `product_facets` | Color, material, style, kind, department, rating | 26 MB |
| `spellings`, `suggestions` | Every word as written; 2,069 suggestions | 4 MB |
| `exam_searches`, `exam_marks` | The practice half of the exam, not online | 8 MB |
| `users`, `search_log` | Only the web app | small |

## What changes with 10 million products?

| Here | There |
|---|---|
| Every search is compared with all meanings | A shortcut index (HNSW), which may miss a few products |
| One database | Several servers, each with a part, and copies for more customers |
| The word index is built again completely | A search server such as OpenSearch that takes single changes |
| One computer makes the numbers in 20 minutes | Many at once, later only for new and changed products |
| No prices | Prices and stock kept apart, because they change all day |

## Decisions

| # | Decision |
|---|---|
| [0001](decisions/0001-search-by-words.md) | Search by words, with an index built by hand |
| [0002](decisions/0002-the-exam.md) | How we measure a search |
| [0003](decisions/0003-search-by-meaning.md) | Search by meaning, with a small model of our own |
| [0004](decisions/0004-both-together.md) | One list out of two |
| [0005](decisions/0005-second-look.md) | A second look at the best results: rejected |
| [0006](decisions/0006-help-for-the-customer.md) | Typing mistakes, suggestions and filters |
| [0007](decisions/0007-final-exam-and-api.md) | The final exam, and a door for other programs |
| [0008](decisions/0008-web-app.md) | A public demo on free servers |
