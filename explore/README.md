# Data exploration tool stack: side-by-side demos

Every demo answers the same small question, **how does GDP per capita relate to democracy
over time?**, on the same data, so you can compare the tools rather than the analyses.

| Layer | Tool | What to look at |
|---|---|---|
| Storage | **Parquet** | `build/to_parquet.py` turns 380 MB of raw CSV into ~115 MB of columnar files |
| Query | **DuckDB** | `duckdb/queries.sql`: SQL straight on Parquet files, pivots, window functions |
| Derive | **Polars + country_converter** | `build/derive.py`: lazy scans, joins, ISO3 harmonisation with a cross-check report |
| Notebook | **marimo** | `marimo/notebook.py`: reactive cells, SQL cells, brush a chart to filter a table |
| Charts (Python) | **Altair**, **Plotly** | `charts/charts.py`: same line + scatter in both; Plotly also does the choropleth |
| Static site | **Observable Framework** | `observable/`: Markdown + JS, DuckDB-WASM in the browser, Observable Plot |
| BI as code | **Evidence** | `evidence/`: Markdown + SQL blocks, built-in charts and a map |
| BI server | **Apache Superset** | `superset/`: Docker, SQL Lab, a three-chart dashboard created by script |

Data: World Bank WDI (GDP per capita PPP, population), V-Dem v16 (liberal and electoral
democracy, regime type) and QoG Standard (corruption perceptions, government effectiveness),
1990-2025, 217 countries. Income groups are terciles of GDP per capita within each year.

## 0. One-time setup (Python)

From the repo root, with the raw files already in `data/raw/` (`scripts/download/fetch.py --only wdi vdem qog_std_ts`):

```sh
uv venv explore/.venv && uv pip install --python explore/.venv/bin/python -r explore/requirements.txt
# or: python3 -m venv explore/.venv && explore/.venv/bin/pip install -r explore/requirements.txt

explore/.venv/bin/python explore/build/to_parquet.py   # raw -> data/parquet/*.parquet   (~30 s)
explore/.venv/bin/python explore/build/derive.py       # -> data/derived/panel.parquet, data/explore.duckdb
explore/.venv/bin/python explore/build/relations.py    # relations survey (web/relations/data/jev-v1.js) -> data/derived/relations_*.parquet
```

All outputs under `data/` are gitignored; rerun the two scripts to rebuild them.
`derive.py` prints which entities each source loses in harmonisation (e.g. V-Dem's Somaliland
and Zanzibar, QoG's USSR and Yugoslavia) so you can see what country_converter decided.

## 1. DuckDB

```sh
explore/.venv/bin/python explore/duckdb/run.py               # prints all six queries
duckdb data/explore.duckdb < explore/duckdb/queries.sql      # same, with the CLI (brew install duckdb)
duckdb -ui data/explore.duckdb                               # DuckDB's local notebook UI in the browser
```

## 2. marimo

```sh
explore/.venv/bin/marimo edit explore/marimo/notebook.py     # edit mode
explore/.venv/bin/marimo run  explore/marimo/notebook.py     # as a read-only app
```

Move the year slider, untick continents, drag a box on the scatter to filter the table below.

`marimo/maps.py` is the map demo: an overview choropleth of a relations metric (Altair);
**click a country** and the cells below redraw how it rates everyone and how everyone rates it,
plus tables of its closest ties, most hostile ties and biggest gaps. Then a liberal-democracy
map with a year slider. Run it with `marimo edit explore/marimo/maps.py`.

## 3. Altair and Plotly

```sh
explore/.venv/bin/python explore/charts/charts.py
open explore/charts/out/*.html
```

Five standalone HTML files: `altair_line`, `altair_scatter` (year slider), `plotly_line`,
`plotly_scatter` (press play to animate 1990-2025), `plotly_choropleth` (year slider).
They load their JS libraries from a CDN, so they need an internet connection.

## 4. Observable Framework

```sh
cd explore/observable
npm install
npm run dev          # http://127.0.0.1:3000, live reload
npm run build        # static site in dist/
```

`src/data/panel.parquet.sh` is a data loader: Framework runs it at build time and serves its
output as a file. The page queries it with `sql` blocks (DuckDB-WASM) and draws with Plot.
The **Maps** page (`src/maps.md`) has the same two maps as the marimo demo: hover a country to
preview, click to lock it.

Both map demos use `explore/shared/countries-110m.json`: the world-atlas 110m TopoJSON
(Natural Earth, ISC licence) with an `iso3` property added via country_converter.

## 5. Evidence

```sh
cd explore/evidence
npm install
npm run sources      # extracts sources/demographics/*.sql from data/explore.duckdb
npm run dev          # http://localhost:3000
```

This is the classic open-source, npm-based Evidence (v40). In 2026 Evidence also launched a
new "Evidence Studio" CLI with different (Markdoc) syntax and a hosted service; the template
repo now defaults to that. The classic packages still work locally with no account.

## 6. Apache Superset (Docker)

```sh
cd explore/superset
docker compose up -d --build                    # first build pulls ~1.5 GB
docker compose exec superset /setup/init.sh     # admin user, DuckDB connection, dataset, charts, dashboard
open http://localhost:8088/superset/dashboard/1/   # admin / admin
docker compose down                             # stop (add -v to also drop Superset's metadata)
```

Superset mounts `data/` read-only and connects with `duckdb:////data/explore.duckdb`. Try
SQL Lab too (SQL menu). `derive.py` writes the DuckDB file in the v1.0 storage format so
Superset's and Evidence's bundled (older) DuckDB versions can open it.

Disk use, roughly: Python venv 850 MB, Observable `node_modules` 90 MB, Evidence
`node_modules` 700 MB, Superset image 1.4 GB. `rm -rf explore/*/node_modules` and
`docker image rm demographics-superset:6.1.0` reclaim them.

## Publishing the Observable site (GitHub Pages)

`.github/workflows/observable-pages.yml` builds `explore/observable` on every push to main that
touches it and deploys it to GitHub Pages (https://mboogerd.github.io/demographics/). CI has no
raw data, so the site reads a small committed snapshot in `explore/site-data/` (the derived
panel and relations Parquet files, ~0.5 MB) that `derive.py` and `relations.py` refresh.
Commit that folder after rebuilding to update the published site.
