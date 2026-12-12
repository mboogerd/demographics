"""Step 1: convert raw downloads (CSV, zipped CSV) to Parquet with DuckDB.

    data/raw/wdi/WDI_CSV.zip                    -> data/parquet/wdi.parquet (long: iso3, indicator, year, value)
                                                   data/parquet/wdi_country.parquet, wdi_series.parquet
    data/raw/vdem/V-Dem-CY-FullOthers-v16_csv.zip -> data/parquet/vdem.parquet (all ~4,600 columns)
    data/raw/qog_std_ts/qog_std_ts_jan26.csv    -> data/parquet/qog.parquet  (all ~1,900 columns)

Zips are extracted one CSV at a time into data/tmp/ and removed straight after,
so peak extra disk use is the largest single CSV (~400 MB for V-Dem).
"""
import glob
import sys
import time
import zipfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
RAW, TMP, OUT = ROOT / "data/raw", ROOT / "data/tmp", ROOT / "data/parquet"
PQ = "(FORMAT parquet, COMPRESSION zstd)"


def extract(zip_path: Path, member: str) -> Path:
    TMP.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        return Path(z.extract(member, TMP))


def newest(pattern: str) -> Path:
    hits = sorted(glob.glob(str(RAW / pattern)))
    if not hits:
        sys.exit(f"missing raw file {pattern}; run scripts/download/fetch.py --only wdi vdem qog_std_ts")
    return Path(hits[-1])


def wdi(con):
    z = newest("wdi/WDI_CSV.zip")
    for member, out in [("WDICountry.csv", "wdi_country"), ("WDISeries.csv", "wdi_series")]:
        f = extract(z, member)
        con.execute(f"COPY (FROM read_csv('{f}', all_varchar=true)) TO '{OUT}/{out}.parquet' {PQ}")
        f.unlink()
    f = extract(z, "WDICSV.csv")
    # Wide (one column per year) -> long, dropping empty cells.
    con.execute(f"""
        COPY (
          UNPIVOT (FROM read_csv('{f}', header=true))
          ON COLUMNS('^[0-9]{{4}}$') INTO NAME year VALUE value
        ) TO '{OUT}/wdi_tmp.parquet' {PQ}""")
    f.unlink()
    con.execute(f"""
        COPY (
          SELECT "Country Code" AS iso3, "Indicator Code" AS indicator,
                 year::INTEGER AS year, value::DOUBLE AS value
          FROM '{OUT}/wdi_tmp.parquet' WHERE value IS NOT NULL
          ORDER BY indicator, iso3, year
        ) TO '{OUT}/wdi.parquet' {PQ}""")
    (OUT / "wdi_tmp.parquet").unlink()


def vdem(con):
    z = newest("vdem/V-Dem-CY-FullOthers-v*_csv.zip")
    member = next(n for n in zipfile.ZipFile(z).namelist() if n.endswith(".csv"))
    f = extract(z, member)
    con.execute(f"COPY (FROM read_csv('{f}', sample_size=-1)) TO '{OUT}/vdem.parquet' {PQ}")
    f.unlink()


def qog(con):
    f = newest("qog_std_ts/qog_std_ts_*.csv")
    con.execute(f"COPY (FROM read_csv('{f}', sample_size=-1)) TO '{OUT}/qog.parquet' {PQ}")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    for step in (wdi, vdem, qog):
        t = time.time()
        step(con)
        print(f"{step.__name__:5s} done in {time.time() - t:4.0f}s")
    for p in sorted(OUT.glob("*.parquet")):
        print(f"  {p.relative_to(ROOT)}  {p.stat().st_size / 1e6:6.1f} MB")
