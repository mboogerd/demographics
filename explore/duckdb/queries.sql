-- DuckDB demo. Run from the repo root, either with the CLI:
--     duckdb data/explore.duckdb < explore/duckdb/queries.sql
-- or without installing the CLI:
--     explore/.venv/bin/python explore/duckdb/run.py

-- 1. Query a raw Parquet file directly, no import step. DuckDB reads only the
--    columns and row groups it needs out of the 9M-row WDI file.
SELECT year, round(value) AS gdp_pc_ppp_nld
FROM 'data/parquet/wdi.parquet'
WHERE indicator = 'NY.GDP.PCAP.PP.KD' AND iso3 = 'NLD' AND year >= 2018
ORDER BY year;

-- 2. Look up WDI indicator codes by keyword.
SELECT "Series Code", "Indicator Name"
FROM 'data/parquet/wdi_series.parquet'
WHERE "Indicator Name" ILIKE '%gdp per capita%'
LIMIT 8;

-- 3. The shared question, on the derived panel table: average liberal democracy
--    score per income tercile, every five years.
PIVOT (
  SELECT year, income_group, avg(libdem) AS libdem
  FROM panel
  WHERE income_group IS NOT NULL AND year % 5 = 0
  GROUP BY ALL
) ON income_group IN ('Low', 'Middle', 'High') USING round(first(libdem), 3)
ORDER BY year;

-- 4. How strongly does (log) income track democracy, year by year?
SELECT year, count(*) AS n, round(corr(log_gdp_pc, libdem), 3) AS r
FROM panel
WHERE log_gdp_pc IS NOT NULL AND libdem IS NOT NULL AND year % 5 = 0
GROUP BY year ORDER BY year;

-- 5. Biggest movers in liberal democracy since 2010, with their GDP growth.
WITH t AS (
  SELECT name, year, libdem, gdp_pc_ppp FROM panel WHERE year IN (2010, 2025)
)
SELECT a.name,
       round(a.libdem, 2) AS libdem_2010, round(b.libdem, 2) AS libdem_2025,
       round(b.libdem - a.libdem, 2) AS change,
       round(100 * (b.gdp_pc_ppp / a.gdp_pc_ppp - 1)) AS gdp_pc_growth_pct
FROM t a JOIN t b ON a.name = b.name AND a.year = 2010 AND b.year = 2025
WHERE b.libdem IS NOT NULL AND a.libdem IS NOT NULL
ORDER BY abs(b.libdem - a.libdem) DESC
LIMIT 10;

-- 6. Window functions: each country's rank in GDP per capita and in democracy, latest year.
SELECT name, year,
       rank() OVER (ORDER BY gdp_pc_ppp DESC) AS gdp_rank,
       rank() OVER (ORDER BY libdem DESC) AS democracy_rank
FROM panel
WHERE year = 2024 AND gdp_pc_ppp IS NOT NULL AND libdem IS NOT NULL
ORDER BY abs(gdp_rank - democracy_rank) DESC
LIMIT 10;
