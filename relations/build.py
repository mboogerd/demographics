"""Assemble raw per-target answers into matrices, metrics, checks, and map data.

  python relations/build.py --run pilot [--compare other-run]

Writes
  web/relations/data/<run>.js    data for the map (window.RELATIONS_DATA)
  data/relations/raw/<run>/checks.md   consistency report

Matrix convention: M[i, j] = rater i's stance toward target j, on 0-1.
Row i is "how i sees the world", column j is "how the world sees j".
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import warnings

import numpy as np

warnings.filterwarnings("ignore", category=RuntimeWarning)  # empty slices in partial runs

sys.path.insert(0, str(Path(__file__).parent))
from prompt import DIMENSIONS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "relations" / "raw"
WEB = ROOT / "web" / "relations" / "data"

# Pairs whose rough direction is not in doubt: (rater, target, min, max) on r.
SANITY = [
    ("CAN", "USA", 0.6, 1.0), ("USA", "GBR", 0.7, 1.0), ("DEU", "FRA", 0.7, 1.0),
    ("NZL", "AUS", 0.7, 1.0), ("RUS", "BLR", 0.6, 1.0), ("PRK", "CHN", 0.55, 1.0),
    ("IRN", "ISR", 0.0, 0.2), ("ISR", "IRN", 0.0, 0.2), ("PRK", "KOR", 0.0, 0.25),
    ("IND", "PAK", 0.0, 0.3), ("PAK", "IND", 0.0, 0.3), ("UKR", "RUS", 0.0, 0.15),
    ("ARM", "AZE", 0.0, 0.3), ("USA", "PRK", 0.0, 0.25), ("CHN", "TWN", 0.0, 0.35),
]


def load_countries():
    with open(Path(__file__).parent / "countries.csv", newline="") as f:
        return list(csv.DictReader(f))


def composite(f, d, a, e):
    """Robustness from atomic scores (all 0-1, 0.5 = neutral).

    Warmth, reliability and alignment set the direction. For positive
    relationships, embeddedness sets how much of the warmth counts as robust:
    a warm but shallow tie is pulled halfway back toward 0.5, a deeply rooted
    one keeps its full value. Hostility is not damped: two adversaries need no
    ties to be robustly opposed (e.g. Israel and Iran).
    """
    base = 0.4 * f + 0.4 * d + 0.2 * a
    if base <= 0.5:
        return base
    return 0.5 + (base - 0.5) * (0.5 + 0.5 * e)


def load_run(run: str, countries):
    idx = {c["iso3"]: i for i, c in enumerate(countries)}
    n = len(countries)
    mats = {k: np.full((n, n), np.nan) for k in DIMENSIONS}
    notes, meta = {}, None
    files = sorted((RAW / run).glob("[A-Z][A-Z][A-Z].json"))
    if not files:
        sys.exit(f"no target files in {RAW / run}")
    for p in files:
        d = json.loads(p.read_text())
        meta = meta or {k: d.get(k) for k in ("model", "effort", "prompt_version", "created", "demo")}
        j = idx[d["target"]]
        unit = d.get("scale") == "unit"  # Jev runs: f, d, a, e already on 0-1; r and c derived
        for row in d["ratings"]:
            i = idx.get(row["iso3"])
            if i is None or i == j:
                continue
            if unit:
                row = {**row, "r": composite(row["f"], row["d"], row["a"], row["e"]),
                       "c": sum(row[f"{k}_conf"] for k in "fdae") / 4}
                for k in DIMENSIONS:
                    mats[k][i, j] = row[k]
                continue
            for k in DIMENSIONS:
                mats[k][i, j] = row[k] / 100
            if row.get("note"):
                notes[f"{row['iso3']}>{d['target']}"] = row["note"]
    meta["n_targets"] = len(files)
    return mats, notes, meta


# ---------------------------------------------------------------- metrics

def pagerank(W: np.ndarray, damping=0.85, iters=200) -> np.ndarray:
    """PageRank where edge i->j with weight W[i, j] is i vouching for j."""
    n = len(W)
    out = W.sum(1, keepdims=True)
    P = np.where(out > 0, W / np.where(out == 0, 1, out), 1 / n)
    v = np.full(n, 1 / n)
    for _ in range(iters):
        v = (1 - damping) / n + damping * v @ P
    return v / v.sum()


def eigenvector(S: np.ndarray, iters=500) -> np.ndarray:
    v = np.ones(len(S))
    for _ in range(iters):
        nv = S @ v
        nv /= np.linalg.norm(nv) or 1
        if np.allclose(nv, v, atol=1e-10):
            break
        v = nv
    return v / v.max()


def compute_metrics(mats, targets_mask) -> dict:
    """Aggregate per-country metrics on robustness (r). NaN where undefined."""
    R = mats["r"]
    n = len(R)
    inbound = np.nanmean(np.where(targets_mask[None, :], R, np.nan), axis=0)
    outbound = np.nanmean(R, axis=1)
    with np.errstate(invalid="ignore"):
        friends = np.nansum(R >= 0.65, axis=0) / np.sum(~np.isnan(R), axis=0)
        foes = np.nansum(R <= 0.35, axis=0) / np.sum(~np.isnan(R), axis=0)
    divis = np.nanstd(R, axis=0)
    # Positive ties only: how far above neutral a rater places the target.
    W = np.nan_to_num(np.clip(R - 0.5, 0, None))
    pr = pagerank(W)
    sym = (W + W.T) / 2
    ev = eigenvector(sym)
    # Hostility-weighted PageRank: whose enemies are themselves central?
    H = np.nan_to_num(np.clip(0.5 - R, 0, None))
    hostile = pagerank(H)

    def clean(v, mask=targets_mask):
        return [None if (not m or np.isnan(x)) else round(float(x), 4) for x, m in zip(v, mask)]

    has_rows = ~np.all(np.isnan(R), axis=1)
    return {
        "inbound": dict(label="How others see it", unit="mean robustness",
                        desc="Average robustness score other countries give this country.",
                        scale="diverging", domain=[0.3, 0.5, 0.7], values=clean(inbound)),
        "outbound": dict(label="How it sees others", unit="mean robustness",
                         desc="Average robustness score this country gives the others.",
                         scale="diverging", domain=[0.3, 0.5, 0.7], values=clean(outbound, has_rows)),
        "net_friends": dict(label="Friends minus foes", unit="share of countries",
                            desc="Share of countries scoring it 0.65+ minus share scoring it 0.35 or less.",
                            scale="diverging", domain=[-0.3, 0, 0.3], values=clean(friends - foes)),
        "pagerank": dict(label="Standing (PageRank)", unit="x average",
                         desc="PageRank on positive ties: being valued by countries that are themselves valued. "
                              "1 = average.", scale="sequential-log",
                         domain=[0.3, 1, 5], values=clean(pr * n)),
        "eigenvector": dict(label="Bloc centrality (eigenvector)", unit="0-1",
                            desc="Eigenvector centrality on mutual positive ties: the core of the largest "
                                 "cluster of friends.", scale="sequential", domain=[0, 1], values=clean(ev)),
        "hostility": dict(label="Adversary standing", unit="x average",
                          desc="PageRank on negative ties: opposed by many, or by those who are themselves "
                               "opposed. 1 = average.", scale="sequential-log-warm",
                          domain=[0.3, 1, 10], values=clean(hostile * n)),
        "divisiveness": dict(label="Divisiveness", unit="std dev",
                             desc="Spread of how others score it. High = loved by some, opposed by others.",
                             scale="sequential", domain=[0.05, 0.2], values=clean(divis)),
        "asymmetry": dict(label="Liked more than it likes", unit="difference",
                          desc="Inbound minus outbound robustness. Positive = others rate it higher than it "
                               "rates them.", scale="diverging", domain=[-0.1, 0, 0.1],
                          values=clean(inbound - outbound, targets_mask & has_rows)),
        "confidence": dict(label="Model confidence", unit="mean, 0-1",
                           desc="How sure the model was about pairs involving this country (data quality).",
                           scale="sequential", domain=[0.2, 0.9],
                           values=clean(np.nanmean(mats["c"], axis=0))),
    }


# ---------------------------------------------------------------- checks

def checks(mats, countries, compare=None) -> str:
    codes = [c["iso3"] for c in countries]
    idx = {c: i for i, c in enumerate(codes)}
    R = mats["r"]
    lines = ["# Consistency checks", ""]
    n_t = int(np.sum(~np.all(np.isnan(R), axis=0)))
    filled = np.sum(~np.isnan(R))
    lines.append(f"- Targets answered: {n_t}/{len(codes)}; filled cells: {filled}")

    both = ~np.isnan(R) & ~np.isnan(R.T)
    np.fill_diagonal(both, False)
    if both.sum() > 10:
        a, b = R[both], R.T[both]
        lines.append(f"- Reciprocity: corr(M, M^T) = {np.corrcoef(a, b)[0, 1]:.3f} over {both.sum() // 2} pairs "
                     f"(expect high but below 1; relations are mostly but not fully mutual)")
        gap = np.where(both, np.abs(R - R.T), -1)
        iu = np.triu_indices_from(gap, 1)
        order = np.argsort(gap[iu])[::-1][:15]
        lines += ["", "## Largest asymmetries (worth eyeballing)", "", "| A | B | A→B | B→A |", "|---|---|---|---|"]
        for o in order:
            i, j = iu[0][o], iu[1][o]
            if gap[i, j] < 0:
                break
            lines.append(f"| {codes[i]} | {codes[j]} | {R[i, j]:.2f} | {R[j, i]:.2f} |")

    # Holistic r against its ingredients.
    comp = (mats["f"] + mats["d"]) / 2
    m = ~np.isnan(R) & ~np.isnan(comp)
    if m.sum() > 10:
        resid = np.abs(R - comp)
        lines += ["", f"- Internal consistency: corr(r, mean(f, d)) = {np.corrcoef(R[m], comp[m])[0, 1]:.3f}; "
                      f"{int(np.sum(resid[m] > 0.2))} cells where r differs from mean(f, d) by more than 0.2"]
    lines.append(f"- Score spread on r: mean {np.nanmean(R):.2f}, std {np.nanstd(R):.2f}, "
                 f"share within 0.45-0.55: {np.mean((R[~np.isnan(R)] >= 0.45) & (R[~np.isnan(R)] <= 0.55)):.0%}")

    lines += ["", "## Sanity pairs", "", "| rater→target | r | expected | ok |", "|---|---|---|---|"]
    for a, b, lo, hi in SANITY:
        v = R[idx[a], idx[b]]
        if np.isnan(v):
            continue
        lines.append(f"| {a}→{b} | {v:.2f} | {lo}-{hi} | {'yes' if lo <= v <= hi else '**NO**'} |")

    if compare is not None:
        R2 = compare["r"]
        m = ~np.isnan(R) & ~np.isnan(R2)
        if m.sum() > 10:
            d = np.abs(R - R2)[m]
            lines += ["", "## Test-retest against comparison run", "",
                      f"- corr = {np.corrcoef(R[m], R2[m])[0, 1]:.3f} over {m.sum()} cells; "
                      f"mean abs diff {d.mean():.3f}; 95th pct {np.percentile(d, 95):.3f}"]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--compare", help="second run of the same targets, for test-retest")
    args = ap.parse_args()

    countries = load_countries()
    mats, notes, meta = load_run(args.run, countries)
    targets_mask = ~np.all(np.isnan(mats["r"]), axis=0)
    metrics = compute_metrics(mats, targets_mask)
    cmp = load_run(args.compare, countries)[0] if args.compare else None
    report = checks(mats, countries, cmp)
    (RAW / args.run / "checks.md").write_text(report)
    print(report)

    def pack(M):
        return [[None if np.isnan(x) else int(round(x * 100)) for x in row] for row in M]

    data = {
        "run": args.run,
        "meta": meta,
        "countries": [{"iso3": c["iso3"], "num": c["iso_numeric"], "name": c["name"]} for c in countries],
        "dimensions": {k: v for k, v in DIMENSIONS.items()},
        "matrix": {k: pack(M) for k, M in mats.items()},
        "notes": notes,
        "metrics": metrics,
    }
    WEB.mkdir(parents=True, exist_ok=True)
    out = WEB / f"{args.run}.js"
    out.write_text("window.RELATIONS_DATA = " + json.dumps(data, separators=(",", ":"), ensure_ascii=False) + ";\n")
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1e3:.0f} KB)")
    # Run list for the map's dropdown: real runs first (newest first), demo last.
    runs = sorted((p.stem for p in WEB.glob("*.js") if p.stem != "runs"),
                  key=lambda r: (r == "demo", -(WEB / f"{r}.js").stat().st_mtime))
    (WEB / "runs.js").write_text("window.RELATIONS_RUNS = " + json.dumps(runs) + ";\n")


if __name__ == "__main__":
    main()
