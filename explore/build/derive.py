"""Step 2: derive one tidy country-year panel with Polars, harmonising countries
to ISO3 with country_converter, and load it into a DuckDB file.

    data/parquet/*.parquet -> data/derived/panel.parquet      (iso3 x year, 1990+)
                              data/derived/countries.parquet  (iso3, name, continent, region)
                              data/explore.duckdb              (tables: panel, countries)

The shared demo question: how does GDP per capita relate to democracy over time?
"""
import logging
from pathlib import Path

import country_converter as coco
import duckdb
import polars as pl

logging.getLogger("country_converter").setLevel(logging.ERROR)  # silence "not found" spam

ROOT = Path(__file__).resolve().parents[2]
PQ, OUT = ROOT / "data/parquet", ROOT / "data/derived"
FIRST_YEAR = 1990  # WDI's PPP GDP series starts here
cc = coco.CountryConverter()


def to_iso3(codes_names: pl.DataFrame, source: str) -> pl.DataFrame:
    """Map a source's (code, name) pairs to ISO3 by *name* with country_converter and
    cross-check against the source's own code. Keep only entities where both agree:
    names coco can't place (WDI aggregates like 'Euro area', historical states) and
    entities it folds into a present-day country (Somaliland -> SOM, Czechoslovakia
    -> CZE) would otherwise create duplicate iso3-year rows."""
    iso = cc.convert(codes_names["name"].to_list(), to="ISO3", not_found=None)
    m = codes_names.with_columns(iso3=pl.Series(iso, dtype=pl.Utf8))
    # Names coco can't read but whose code is a real ISO3 (QoG's "Congo (the)") are kept.
    code_is_iso3 = codes_names["code"].is_in(cc.data["ISO3"].tolist())
    m = m.with_columns(pl.when(pl.col("iso3") == pl.col("name")).then(pl.when(code_is_iso3).then("code"))
                       .otherwise("iso3").alias("iso3"))
    ok = m.filter(pl.col("iso3") == pl.col("code"))
    bad = m.join(ok, on=["code", "name"], how="anti").sort("name")
    print(f"{source:5s}: {ok.height:3d} countries kept; dropped: "
          + ", ".join(f"{r['name']} ({r['code']}{'->' + r['iso3'] if r['iso3'] else ''})" for r in bad.iter_rows(named=True)))
    return ok.select("code", "iso3").unique()  # a code can appear under two names (QoG: "Sudan", "Sudan (the)")


# --- WDI: GDP per capita (PPP, constant 2021 $) and population -------------------
wdi_country = pl.read_parquet(PQ / "wdi_country.parquet")
# Aggregates (World, Euro area, ...) have an empty Region in WDICountry.
wdi_names = (wdi_country.filter(pl.col("Region").is_not_null())
             .select(code="Country Code", name="Table Name"))
wdi = (pl.scan_parquet(PQ / "wdi.parquet")
       .filter(pl.col("indicator").is_in(["NY.GDP.PCAP.PP.KD", "SP.POP.TOTL"]) & (pl.col("year") >= FIRST_YEAR))
       .collect()
       .pivot(on="indicator", index=["iso3", "year"], values="value")
       .rename({"iso3": "code", "NY.GDP.PCAP.PP.KD": "gdp_pc_ppp", "SP.POP.TOTL": "population"})
       .join(to_iso3(wdi_names, "WDI"), on="code")
       .drop("code"))

# --- V-Dem: liberal + electoral democracy, regime type ---------------------------
vdem = (pl.scan_parquet(PQ / "vdem.parquet")
        .filter(pl.col("year") >= FIRST_YEAR)
        .select(code="country_text_id", name="country_name", year=pl.col("year").cast(pl.Int32),
                libdem="v2x_libdem", polyarchy="v2x_polyarchy", regime="v2x_regime")
        .collect())
vdem = (vdem.join(to_iso3(vdem.select("code", "name").unique(), "V-Dem"), on="code")
        .drop("code", "name")
        .with_columns(regime=pl.col("regime").cast(pl.Int8).replace_strict(
            {0: "Closed autocracy", 1: "Electoral autocracy", 2: "Electoral democracy", 3: "Liberal democracy"},
            default=None, return_dtype=pl.Utf8)))

# --- QoG: two governance measures it bundles from other publishers ----------------
qog = (pl.scan_parquet(PQ / "qog.parquet")
       .filter(pl.col("year") >= FIRST_YEAR)
       .select(code="ccodealp", name="cname", year=pl.col("year").cast(pl.Int32),
               corruption_cpi="ti_cpi", gov_effectiveness="wbgi_gee")
       .collect())
qog = (qog.join(to_iso3(qog.select("code", "name").unique(), "QoG"), on="code")
       .drop("code", "name"))

# --- Join on (iso3, year) and add names/regions from country_converter ----------
panel = (wdi.join(vdem, on=["iso3", "year"], how="full", coalesce=True)
            .join(qog, on=["iso3", "year"], how="full", coalesce=True)
            .with_columns(log_gdp_pc=pl.col("gdp_pc_ppp").log10())
            # Income tercile within each year, so the groups stay comparable over time.
            .with_columns(income_group=(pl.col("gdp_pc_ppp").rank() / pl.col("gdp_pc_ppp").count() * 3)
                          .ceil().over("year").cast(pl.Int8)
                          .replace_strict({1: "Low", 2: "Middle", 3: "High"}, default=None, return_dtype=pl.Utf8))
            .sort("iso3", "year"))

isos = panel["iso3"].unique().sort().to_list()
countries = pl.DataFrame({
    "iso3": isos,
    "name": cc.convert(isos, src="ISO3", to="name_short"),
    "continent": cc.convert(isos, src="ISO3", to="continent"),
    "region": cc.convert(isos, src="ISO3", to="UNregion"),
})
panel = panel.join(countries, on="iso3").select(
    "iso3", "name", "continent", "region", "year", "gdp_pc_ppp", "log_gdp_pc", "income_group", "population",
    "libdem", "polyarchy", "regime", "corruption_cpi", "gov_effectiveness")

OUT.mkdir(parents=True, exist_ok=True)
panel.write_parquet(OUT / "panel.parquet", compression="zstd")
# Committed snapshot for the Observable site (built in CI, which has no raw data).
panel.write_parquet(ROOT / "explore/site-data/panel.parquet", compression="zstd")
countries.write_parquet(OUT / "countries.parquet", compression="zstd")

db = ROOT / "data/explore.duckdb"
db.unlink(missing_ok=True)
with duckdb.connect() as con:
    # Write an old storage format so tools that bundle an older DuckDB (Evidence,
    # Superset's duckdb-engine, the DuckDB CLI from Homebrew) can still open the file.
    con.execute(f"ATTACH '{db}' AS explore (STORAGE_VERSION 'v1.0.0')")
    con.execute(f"CREATE TABLE explore.panel AS FROM '{OUT / 'panel.parquet'}'")
    con.execute(f"CREATE TABLE explore.countries AS FROM '{OUT / 'countries.parquet'}'")
print(f"panel: {panel.height} rows, {panel['iso3'].n_unique()} countries, "
      f"{panel['year'].min()}-{panel['year'].max()} -> data/derived/panel.parquet, data/explore.duckdb")
