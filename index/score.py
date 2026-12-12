"""Step 2 of the future prospects index: normalise, impute, aggregate and run the
Monte Carlo uncertainty bands.

    data/derived/prospects/indicators_long.parquet  (from index/extract.py)
      -> data/derived/prospects/scores.parquet         one row per country: S, F, FP, 14 pillars, bands, coverage
         data/derived/prospects/indicator_scores.parquet  country x indicator: raw value, year, 0-100 score, imputed flag

The functions here are reused by index/backtest.py with an earlier as-of year.
Run from the repo root:  python index/score.py
"""
from __future__ import annotations

import json
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.impute import IterativeImputer
from sklearn.linear_model import BayesianRidge

warnings.filterwarnings("ignore", category=RuntimeWarning)
warnings.filterwarnings("ignore", message=".*IterativeImputer.*")

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/derived/prospects"
CFG = yaml.safe_load(open(ROOT / "index/indicators.yaml"))
PILLARS = CFG["pillars"]
IND = CFG["indicators"]
S_PILLARS = [p for p, v in PILLARS.items() if v["score"] == "S"]
F_PILLARS = [p for p, v in PILLARS.items() if v["score"] == "F"]
UNIVERSE = pd.read_csv(ROOT / "relations/countries.csv", dtype=str)

HORIZON = 25          # years ahead (2025 -> 2050)
HALF_LIFE = 10        # trend momentum halves every 10 years
H_EFF = HALF_LIFE / np.log(2) * (1 - 0.5 ** (HORIZON / HALF_LIFE))  # ~11.9 "full-trend years"
STALE = 5             # carry a value forward at most this many years
MIN_COVERAGE = 0.6    # share of indicators a country needs to be scored
MAX_EMPTY_PILLARS = 2  # of 16; e.g. Cuba has no IMF macro data and no AI data
N_IMPUTE = 20
RISK_QUANTILE = 0.25  # imputed values in S1-S5 lean pessimistic
RISK_PILLARS = {"S1", "S2", "S3", "S4", "S5"}
DEFAULTS = dict(level_share=0.6, p=-2.0)


def load_long() -> pd.DataFrame:
    return pd.read_parquet(OUT / "indicators_long.parquet")


def prep_raw(v: pd.Series, spec: dict) -> pd.Series:
    """Cap, band and transform raw values (vectorised)."""
    v = v.astype(float)
    if "cap" in spec:
        v = v.clip(*spec["cap"])
    if "band" in spec:
        lo, hi = spec["band"]
        v = np.maximum(lo - v, 0) + np.maximum(v - hi, 0)
    t = spec.get("transform", "none")
    if t == "log":
        v = np.log(v.clip(lower=1e-3))
    elif t == "log1p":
        v = np.log1p(v.clip(lower=0))
    return v


def goalposts(long: pd.DataFrame) -> dict[str, tuple[float, float]]:
    """Fixed goalposts per indicator: 2.5th and 97.5th percentile of the transformed 2000-2026 panel."""
    gp = {}
    for ind, spec in IND.items():
        d = long[(long.indicator == ind) & (long.year >= 2000)]
        x = prep_raw(d.value, spec).dropna()
        if x.empty:  # e.g. network indicators while index/network.py computes partners' prospects
            continue
        lo, hi = np.nanpercentile(x, [2.5, 97.5])
        if hi - lo < 1e-9:
            hi = lo + 1
        gp[ind] = (lo, hi)
    return gp


def to_score(x: pd.Series, ind: str, gp: dict) -> pd.Series:
    lo, hi = gp[ind]
    s = ((x - lo) / (hi - lo)).clip(0, 1) * 100
    return s if IND[ind]["dir"] > 0 else 100 - s


def snapshot(long: pd.DataFrame, T: int, official: bool) -> pd.DataFrame:
    """Per country x indicator: current raw value (latest within STALE years of T), its year,
    10-year slope and projected raw value at T+HORIZON. official=False ignores published projections
    and anything observed after T (backtest mode)."""
    obs = long[(long.kind == "obs") & (long.year <= (T + 1 if official else T)) & (long.year >= T - STALE)]
    obs = obs[obs.indicator.isin(IND)]
    cur = obs.sort_values("year").groupby(["iso3", "indicator"]).tail(1).rename(columns={"value": "raw", "year": "raw_year"})
    # trend over the last 10 years
    hist = long[(long.kind == "obs") & (long.year <= T) & (long.year > T - 10) & long.indicator.isin(IND)]

    def slope(g: pd.DataFrame) -> float:
        if g.year.nunique() < 5 or g.year.max() - g.year.min() < 5:
            return np.nan
        return np.polyfit(g.year, g.value, 1)[0]

    sl = hist.groupby(["iso3", "indicator"]).apply(slope, include_groups=False).rename("slope").reset_index()
    snap = cur[["iso3", "indicator", "raw", "raw_year"]].merge(sl, how="left")
    if official:
        pr = long[(long.kind == "proj")].sort_values("year").groupby(["iso3", "indicator"]).tail(1)
        pr = pr[["iso3", "indicator", "value"]].rename(columns={"value": "proj_official"})
        snap = snap.merge(pr, how="outer")
    else:
        snap["proj_official"] = np.nan
    return snap


def project(snap: pd.DataFrame) -> pd.DataFrame:
    s = snap.copy()
    kind = s.indicator.map(lambda i: IND[i]["proj"])
    trend = s.raw + s.slope * H_EFF
    s["proj_raw"] = np.where((kind == "official") & s.proj_official.notna(), s.proj_official,
                             np.where(kind.isin(["trend", "official"]) & trend.notna(), trend, s.raw))
    # Indicators that only exist as a projection (ViEWS, CCKP heat): current = projection
    s["raw"] = s.raw.fillna(s.proj_raw)
    return s


def score_matrix(snap: pd.DataFrame, gp: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    cur, prj = {}, {}
    for ind, g in snap.groupby("indicator"):
        if ind not in IND:
            continue
        if "exempt" in IND[ind]:
            g = g[~g.iso3.isin(CFG["exempt_lists"][IND[ind]["exempt"]])]
        spec = IND[ind]
        cur[ind] = pd.Series(to_score(prep_raw(g.raw, spec), ind, gp).values, index=g.iso3.values)
        prj[ind] = pd.Series(to_score(prep_raw(g.proj_raw, spec), ind, gp).values, index=g.iso3.values)
    C = pd.DataFrame(cur).reindex(columns=[i for i in IND if i in cur])
    P = pd.DataFrame(prj).reindex(columns=C.columns)
    return C, P


def countries_meta() -> pd.DataFrame:
    meta = pd.read_parquet(ROOT / "data/derived/countries.parquet") if (ROOT / "data/derived/countries.parquet").exists() else None
    u = UNIVERSE[["iso3", "name"]].copy()
    if meta is not None:
        u = u.merge(meta[["iso3", "continent", "region"]], how="left")
    u["continent"] = u.continent.fillna({"XKX": "Europe", "TWN": "Asia"}.get) if "continent" in u else "?"
    u.loc[u.iso3 == "XKX", ["continent", "region"]] = ["Europe", "Southern Europe"]
    u.loc[u.iso3 == "TWN", ["continent", "region"]] = ["Asia", "Eastern Asia"]
    return u.set_index("iso3")


@dataclass
class Imputed:
    current: list[pd.DataFrame]   # N_IMPUTE draws of country x indicator current scores
    projected: list[pd.DataFrame]
    observed: pd.DataFrame         # bool mask of really observed current values
    coverage: pd.Series            # share of indicators observed
    scored: pd.Index               # countries meeting the coverage rule
    empty_pillars: pd.DataFrame    # bool: pillar had no observed indicator (fully imputed)


def impute(C: pd.DataFrame, P: pd.DataFrame, meta: pd.DataFrame, seed: int = 0) -> Imputed:
    C = C.reindex(meta.index)
    P = P.reindex(meta.index)
    observed = C.notna()
    coverage = observed.mean(axis=1)
    pill = pd.Series({i: IND[i]["pillar"] for i in C.columns})
    active = [p for p in PILLARS if (pill == p).any()]  # pillars with data at this as-of year
    has_pillar = pd.DataFrame({p: observed[pill.index[pill == p]].any(axis=1) for p in active})
    # At least 60% of indicators observed, and at most two pillars with no data at all (fully imputed)
    scored = C.index[(coverage >= MIN_COVERAGE) & ((~has_pillar).sum(axis=1) <= MAX_EMPTY_PILLARS)]
    # Impute among scored countries only, with continent dummies as auxiliary columns
    X = C.loc[scored]
    dummies = pd.get_dummies(meta.loc[scored, "continent"].fillna("?"), dtype=float) * 50
    Z = pd.concat([X, dummies], axis=1)
    na = [c for c in X.columns if IND[c].get("no_impute") or "exempt" in IND[c]]
    draws = []
    for k in range(N_IMPUTE):
        imp = IterativeImputer(estimator=BayesianRidge(), sample_posterior=True, max_iter=15,
                               random_state=seed + k, min_value=0, max_value=100)
        draws.append(pd.DataFrame(imp.fit_transform(Z), index=Z.index, columns=Z.columns)[X.columns])
    stack = np.stack([d.values for d in draws])
    mean = stack.mean(0)
    q = np.quantile(stack, RISK_QUANTILE, axis=0)
    risk_cols = np.array([pill[c] in RISK_PILLARS for c in X.columns])
    shift = np.where(risk_cols[None, :], q - mean, 0.0)  # pessimistic lean for missing risk data
    cur_draws, prj_draws = [], []
    obs_mask = observed.loc[scored].values
    for d in draws:
        v = np.where(obs_mask, X.values, d.values + shift).clip(0, 100)
        for c in na:  # "not applicable": leave missing so the pillar averages the rest
            j = X.columns.get_loc(c)
            v[:, j] = np.where(obs_mask[:, j], v[:, j], np.nan)
        cd = pd.DataFrame(v, index=X.index, columns=X.columns)
        pd_ = P.loc[scored].copy()
        # missing projection: use the imputed current score
        pd_ = pd_.where(pd_.notna() & obs_mask, cd)
        cur_draws.append(cd)
        prj_draws.append(pd_)
    return Imputed(cur_draws, prj_draws, observed.loc[scored], coverage, scored, (~has_pillar).loc[scored])


def pillar_scores(cur: pd.DataFrame, prj: pd.DataFrame, level_share: float) -> pd.DataFrame:
    blend = level_share * cur + (1 - level_share) * prj
    out = {}
    for p in PILLARS:
        cols = [i for i in cur.columns if IND[i]["pillar"] == p]
        if not cols:
            continue
        groups = pd.Series({i: IND[i].get("group", i) for i in cols})
        g = blend[cols].T.groupby(groups.values).mean().T  # average within concept groups first
        out[p] = g.mean(axis=1)
    return pd.DataFrame(out)


PILLAR_FLOOR = 10  # for aggregation only: scores below 10 count as 10, so one pillar at ~0 cannot zero out S


def floored(pil: pd.DataFrame) -> pd.DataFrame:
    return pil.clip(lower=PILLAR_FLOOR)


def power_mean(X: np.ndarray, w: np.ndarray, p: float) -> np.ndarray:
    w = w / w.sum(axis=-1, keepdims=True)
    if abs(p) < 1e-9:
        return np.exp((np.log(X) * w).sum(-1))
    return ((X ** p) * w).sum(-1) ** (1 / p)


def combine(pil: pd.DataFrame, wS: dict | None = None, wF: dict | None = None, p: float = DEFAULTS["p"]) -> pd.DataFrame:
    """wS/wF map pillar -> weight (missing pillars weigh 1). Pillars absent from `pil`
    (e.g. AI pillars in early backtest years, before any data existed) are left out."""
    sc = [k for k in S_PILLARS if k in pil]
    fc = [k for k in F_PILLARS if k in pil]
    ws = np.array([(wS or {}).get(k, 1.0) for k in sc])
    wf = np.array([(wF or {}).get(k, 1.0) for k in fc])
    S = power_mean(floored(pil[sc]).values, ws, p)
    F = power_mean(floored(pil[fc]).values, wf, 0.0)
    return pd.DataFrame({"S": S, "F": F, "FP": np.sqrt(S * F)}, index=pil.index)


def point_estimate(imp: Imputed, level_share=DEFAULTS["level_share"], wS=None, wF=None, p=DEFAULTS["p"]):
    pils = [pillar_scores(c, q, level_share) for c, q in zip(imp.current, imp.projected)]
    pil = sum(pils) / len(pils)
    return pil, combine(pil, wS, wF, p)


def monte_carlo(imp: Imputed, n: int = 1000, seed: int = 42, wS=None, wF=None) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    # Precompute pillar scores per imputation draw for a grid of level shares
    shares = np.round(np.arange(0.4, 0.81, 0.05), 2)
    cache = {(k, s): pillar_scores(imp.current[k], imp.projected[k], s) for k in range(N_IMPUTE) for s in shares}
    res = {m: [] for m in ["S", "F", "FP"]}
    for _ in range(n):
        k, s = rng.integers(N_IMPUTE), rng.choice(shares)
        p = rng.uniform(-4, -1)
        ws = {q: (wS or {}).get(q, 1.0) * rng.uniform(0.5, 1.5) for q in S_PILLARS}
        wf = {q: (wF or {}).get(q, 1.0) * rng.uniform(0.5, 1.5) for q in F_PILLARS}
        c = combine(cache[(k, s)], ws, wf, p)
        for m in res:
            res[m].append(c[m].values)
    idx = imp.scored
    out = {}
    for m, vals in res.items():
        A = np.vstack(vals)  # n x countries
        ranks = (-A).argsort(1).argsort(1) + 1
        out[f"{m}_lo"], out[f"{m}_hi"] = np.percentile(A, 5, 0), np.percentile(A, 95, 0)
        out[f"{m}_rank_lo"], out[f"{m}_rank_hi"] = np.percentile(ranks, 5, 0), np.percentile(ranks, 95, 0)
    return pd.DataFrame(out, index=idx)


def build(T: int = 2025, official: bool = True, long: pd.DataFrame | None = None, gp: dict | None = None, seed: int = 0):
    long = load_long() if long is None else long
    gp = goalposts(long) if gp is None else gp
    snap = project(snapshot(long, T, official))
    C, P = score_matrix(snap, gp)
    meta = countries_meta()
    imp = impute(C, P, meta, seed)
    return snap, C, imp, meta, gp


def main() -> None:
    long = load_long()
    snap, C, imp, meta, gp = build(2025, True, long)
    # Pillar weights: equal (theory), nudged by the backtest if index/backtest.py has been run
    bt = OUT / "backtest.json"
    wS = wF = None
    if bt.exists():
        w = json.load(open(bt))["weights"]
        wS, wF = w["S"], w["F"]
        print("using backtest-nudged weights:", {k: round(v, 2) for k, v in (wS | wF).items()})
    pil, comb = point_estimate(imp, wS=wS, wF=wF)
    mc = monte_carlo(imp, wS=wS, wF=wF)
    scores = meta.loc[imp.scored, ["name", "continent", "region"]].join(comb).join(pil).join(mc)
    scores["coverage"] = imp.coverage.loc[imp.scored]
    scores["imputed_pillars"] = imp.empty_pillars.apply(lambda r: ",".join(r.index[r]), axis=1)
    for m in ["S", "F", "FP"]:
        scores[f"{m}_rank"] = scores[m].rank(ascending=False, method="min").astype(int)
    scores = scores.sort_values("FP", ascending=False)
    unscored = meta.index.difference(imp.scored)
    print(f"scored {len(scores)} countries; not scored ({len(unscored)}): {', '.join(meta.loc[unscored, 'name'])}")
    scores.reset_index(names="iso3").to_parquet(OUT / "scores.parquet", index=False)

    # Indicator-level detail for the site's country panel
    s = snap.copy()
    rows = []
    for ind, g in s.groupby("indicator"):
        g = g.set_index("iso3")
        sc = C[ind] if ind in C else pd.Series(dtype=float)
        imputed_mean = pd.concat([d[ind] for d in imp.current], axis=1).mean(axis=1)
        for iso in imp.scored:
            obs = iso in g.index and pd.notna(g.at[iso, "raw"]) and pd.notna(sc.get(iso))
            rows.append({"iso3": iso, "indicator": ind,
                         "raw": g.at[iso, "raw"] if obs else np.nan,
                         "raw_year": g.at[iso, "raw_year"] if obs else np.nan,
                         "score": sc.get(iso) if obs else imputed_mean.get(iso),
                         "imputed": not obs})
    det = pd.DataFrame(rows)
    # indicators no country has
    det.to_parquet(OUT / "indicator_scores.parquet", index=False)
    pd.set_option("display.width", 200)
    print(scores[["name", "FP", "S", "F", "FP_rank_lo", "FP_rank_hi", "coverage"]].head(25).round(1).to_string())
    print(scores[["name", "FP", "S", "F", "FP_rank_lo", "FP_rank_hi", "coverage"]].tail(15).round(1).to_string())


if __name__ == "__main__":
    main()
