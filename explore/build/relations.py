"""Step 3 (optional): the country-relations survey as tidy Parquet for the map demos.

    web/relations/data/<run>.js -> data/derived/relations_pairs.parquet    (rater, target, 6 scores on 0-1)
                                   data/derived/relations_metrics.parquet  (one row per country, 9 metrics)
                                   data/derived/relations_metrics_meta.json (label, description, scale per metric)

Usage: explore/.venv/bin/python explore/build/relations.py [--run jev-v1]
"""
import argparse
import json
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/derived"

ap = argparse.ArgumentParser()
ap.add_argument("--run", default="jev-v1")
run = ap.parse_args().run

js = (ROOT / f"web/relations/data/{run}.js").read_text()
d = json.loads(js[js.index("=") + 1:].strip().rstrip(";"))
iso = [c["iso3"] for c in d["countries"]]
names = {c["iso3"]: c["name"] for c in d["countries"]}

# matrix[dim][rater][target], integers 0-100 or null
pairs = pl.DataFrame({
    "rater": [r for r in iso for _ in iso],
    "target": [t for _ in iso for t in iso],
    **{name: [None if v is None else v / 100 for row in d["matrix"][k] for v in row]
       for k, name in d["dimensions"].items()},
}).filter(pl.col("rater") != pl.col("target")).drop_nulls("robustness")
pairs = pairs.with_columns(rater_name=pl.col("rater").replace_strict(names),
                           target_name=pl.col("target").replace_strict(names))

metrics = pl.DataFrame({"iso3": iso, "name": [names[i] for i in iso],
                        **{k: m["values"] for k, m in d["metrics"].items()}})
meta = {k: {f: m[f] for f in ("label", "unit", "desc", "scale", "domain") if f in m}
        for k, m in d["metrics"].items()}

OUT.mkdir(parents=True, exist_ok=True)
pairs.write_parquet(OUT / "relations_pairs.parquet", compression="zstd")
metrics.write_parquet(OUT / "relations_metrics.parquet", compression="zstd")
(OUT / "relations_metrics_meta.json").write_text(json.dumps({"run": run, "meta": d["meta"], "metrics": meta}, indent=1))
# Committed snapshot for the Observable site (built in CI, which has no raw data).
SITE = ROOT / "explore/site-data"
for f in ("relations_pairs.parquet", "relations_metrics.parquet", "relations_metrics_meta.json"):
    (SITE / f).write_bytes((OUT / f).read_bytes())
print(f"{run}: {pairs.height} rated pairs, {metrics.height} countries -> data/derived/relations_*.parquet")
