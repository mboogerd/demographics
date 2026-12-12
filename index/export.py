"""Step 4 of the future prospects index: write the public snapshot the Observable site reads.

    data/derived/prospects/{scores,indicator_scores}.parquet, backtest.json
      -> explore/site-data/prospects.parquet             one row per country (scores, ranks, 90% bands)
         explore/site-data/prospects_indicators.parquet  country x indicator 0-100 score, data year, imputed flag
         explore/site-data/prospects_meta.json           pillars, indicator labels and sources, weights, backtest

Only derived 0-100 scores are published, never raw source values. Licence: CC BY-NC-SA 4.0
(V-Dem is share-alike, WHO GHO is non-commercial share-alike). Run: python index/export.py
"""
import json
from datetime import date

import numpy as np
import pandas as pd

import score

SITE = score.ROOT / "explore/site-data"

s = pd.read_parquet(score.OUT / "scores.parquet")
cols = (["iso3", "name", "continent", "region", "FP", "S", "F", "FP_rank", "S_rank", "F_rank"]
        + score.S_PILLARS + score.F_PILLARS
        + [f"{m}_{k}" for m in ["FP", "S", "F"] for k in ["lo", "hi", "rank_lo", "rank_hi"]]
        + ["coverage", "imputed_pillars"])
out = s[cols].copy()
num = out.select_dtypes("number").columns
out[num] = out[num].round(1)
# S9: who backs and who pressures each country most (share of its ally / rival total), from index/network.py
net = score.OUT / "network_detail.parquet"
if net.exists():
    names = dict(zip(score.UNIVERSE.iso3, score.UNIVERSE.name))
    nd = pd.read_parquet(net).set_index("iso3")
    def named(x):
        return "; ".join(f"{names.get(t.split()[0], t.split()[0])} {t.split()[1]}" for t in x.split(", ") if t and not t.endswith(" 0%")) if x else ""
    out["top_allies"] = out.iso3.map(nd.top_allies.map(named))
    out["top_rivals"] = out.iso3.map(nd.top_rivals.map(named))
for c in ["FP_rank", "S_rank", "F_rank"]:
    out[c] = out[c].astype("int32")  # int64 would arrive as BigInt in the browser
out.to_parquet(SITE / "prospects.parquet", index=False)

d = pd.read_parquet(score.OUT / "indicator_scores.parquet")
d = d[["iso3", "indicator", "score", "raw_year", "imputed"]].copy()
d["score"] = d.score.round(1)
d["raw_year"] = d.raw_year.astype("Int32")
d.to_parquet(SITE / "prospects_indicators.parquet", index=False)

bt = json.load(open(score.OUT / "backtest.json"))
meta = {
    "as_of": str(date.today()),
    "reference_year": 2025,
    "horizon_year": 2050,
    "licence": "CC BY-NC-SA 4.0",
    "pillars": score.PILLARS,
    "indicators": {k: {f: v[f] for f in ("pillar", "label", "source", "dir", "proj") if f in v} for k, v in score.IND.items()},
    "weights": bt["weights"]["S"] | bt["weights"]["F"],
    "params": {"level_share": score.DEFAULTS["level_share"], "p": score.DEFAULTS["p"], "pillar_floor": score.PILLAR_FLOOR,
               "min_coverage": score.MIN_COVERAGE},
    "backtest": {k: bt[k] for k in ("origins", "window_years", "n_country_origins", "event_rate", "auc", "auc_by_event",
                                    "flourishing", "out_of_sample")},
    "not_scored": sorted(set(score.UNIVERSE.iso3) - set(out.iso3)),
}
json.dump(meta, open(SITE / "prospects_meta.json", "w"), indent=1, default=float)
print(f"wrote {len(out)} countries, {len(d):,} indicator scores to {SITE}")
