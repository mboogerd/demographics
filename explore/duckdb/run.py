"""Run queries.sql against data/explore.duckdb and print each result (no CLI needed)."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sql = (Path(__file__).parent / "queries.sql").read_text()
con = duckdb.connect(str(ROOT / "data/explore.duckdb"), read_only=True)
con.execute(f"SET file_search_path = '{ROOT}'")  # so 'data/parquet/...' resolves from anywhere

for stmt in filter(str.strip, sql.split(";")):
    title = next((l for l in stmt.splitlines() if l.startswith("-- ") and l[3:4].isdigit()), "")
    print(f"\n{title}")
    con.sql(stmt).show(max_width=140)
