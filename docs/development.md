# Development

## Set up

Needs Python 3.12 and Docker. In Google Cloud Shell, `bash scripts/cloud_shell.sh` does everything except the last
line. Anywhere else:

```bash
docker run -d --name searchlight-db -p 127.0.0.1:5433:5432 -e POSTGRES_USER=searchlight \
    -e POSTGRES_PASSWORD=searchlight -e POSTGRES_DB=searchlight pgvector/pgvector:pg16
export DATABASE_URL=postgresql://searchlight:searchlight@localhost:5433/searchlight
pip install -r requirements.txt
python scripts/setup_database.py     # catalogue, word index, filters, practice exam
python scripts/build_meanings.py     # 10 to 25 minutes, can be interrupted
```

No keys are needed.

## Commands

```bash
streamlit run ui/app.py                                   # the web app, port 8501
python scripts/api.py                                     # the API, port 8080, with a page to try it
python scripts/shop.py "Lighting"                         # what does the shop sell?
python scripts/search.py                                  # search again and again
python scripts/search.py sofa color:gray material:leather --compare
python scripts/search.py "?cof"                           # suggestions
python scripts/speed.py                                   # 1, 5 and 20 customers at the same time
python -m pytest                                          # needs PostgreSQL, downloads nothing
```

## Measuring

```bash
python scripts/measure.py                       # all ways of searching, practice half
python scripts/measure.py --duel words shop     # where does which one win?
python scripts/measure.py --look "enclosed shoe rack"
python scripts/try_settings.py                  # BM25
python scripts/try_meanings.py                  # needs build_meanings.py --all
python scripts/try_together.py                  # nine ways to put two lists together
python scripts/try_second_look.py               # two judges, 10 to 20 minutes
python scripts/final_exam.py                    # shows the saved result; it was taken once
```

If you change a setting of the search, `tests/test_final.py` fails: the published marks belong to the search of
the final exam. Measure the change with the practice half. For a new final exam, new searches are needed.

## API

```bash
curl "localhost:8080/search?q=ligth+bulb&color=white&limit=3"
curl "localhost:8080/suggest?q=cof"
curl "localhost:8080/products/OR-09969"
```

## Put it online

1. **Neon:** create a project named `searchlight` and copy its connection string.
2. **Copy the shop:** `python scripts/copy_online.py`, and paste the connection string when it asks.
3. **Streamlit Cloud:** *Create app* from this repository, branch `main`, file `ui/app.py`. Under *Advanced
   settings* choose Python 3.12 and add the secret:

   ```toml
   DATABASE_URL = "postgresql://..."
   ```

The app creates the demo accounts and downloads the model (67 MB) when it starts.

## Diagrams

`docs/images/source/make_diagrams.py` draws them (`pip install playwright`).
