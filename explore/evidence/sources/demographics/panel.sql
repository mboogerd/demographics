-- `npm run sources` runs this against the DuckDB file and caches the result as Parquet;
-- pages then query `demographics.panel` in the browser with DuckDB-WASM.
SELECT iso3, name, continent, year, gdp_pc_ppp, income_group, population, libdem, regime
FROM panel
