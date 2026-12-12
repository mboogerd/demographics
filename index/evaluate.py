"""Independent checks of the future prospects index (see docs/prospects-evaluation.md).

Re-runs the rolling-origin backtest with extra diagnostics:
  1. onset-only AUC (countries with no setback in the previous 10 years)
  2. leakage probes: goalposts from data up to the origin only; dropping the ex-post coded
     V-Dem autocratisation episode; indicator coverage per origin
  3. does the composite beat its own best pillar, and simple external indices (FSI, WGI)?
  4. current scores against benchmarks (FSI 2023, INFORM, HDI, SDG Index, Legatum) and the largest disagreements
  5. sensitivity of today's ranks to aggregation choices and to dropping each pillar

Run from the repo root after index/extract.py, score.py and backtest.py:
    python index/evaluate.py
Writes data/derived/prospects/evaluation.json. The numbers in docs/prospects-evaluation.md were
produced on the 14-pillar version (commit a008bb3).
"""
from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

import score
import backtest as bt

score.N_IMPUTE = 5
ORIGINS = bt.ORIGINS
RAW = score.ROOT / "data/raw"
_cc = None


def to_iso(names: pd.Series) -> pd.Series:
    """Country names to ISO3 (same matcher as extract.py, without running it)."""
    global _cc
    import country_converter as coco
    import logging
    logging.getLogger("country_converter").setLevel(logging.ERROR)
    _cc = _cc or coco.CountryConverter()
    fixes = {"Kosovo": "XKX", "Taiwan": "TWN"}
    u = {n: fixes.get(n) or _cc.convert(n, to="ISO3", not_found=None) for n in names.astype(str).unique()}
    return names.astype(str).map(lambda n: u[n] if isinstance(u[n], str) else None)


EV = ["conflict", "coup", "high_inflation", "life_exp_drop", "income_collapse"]


def auc(y, s):
    m = ~(pd.isna(y) | pd.isna(s))
    if m.sum() < 20 or pd.Series(y[m]).nunique() < 2:
        return None
    return round(float(roc_auc_score(y[m], s[m])), 3)


def goalposts_upto(long, T, full_gp):
    """Goalposts from data observed up to T only (falls back to full-panel goalposts if < 30 values)."""
    gp = {}
    for ind, spec in score.IND.items():
        d = long[(long.indicator == ind) & (long.kind == "obs") & (long.year <= T) & (long.year >= T - 15)]
        x = score.prep_raw(d.value, spec).dropna()
        if len(x) < 30:
            gp[ind] = full_gp[ind]
            continue
        lo, hi = np.nanpercentile(x, [2.5, 97.5])
        gp[ind] = (lo, hi if hi - lo > 1e-9 else lo + 1)
    return gp


def fsi_panel():
    rows = []
    for p in sorted(RAW.glob("fsi/*.xlsx")):
        d = pd.read_excel(p)
        y = int(re.search(r"(20\d\d)", p.name).group(1))
        rows.append(pd.DataFrame({"iso3": to_iso(d.Country), "year": y, "fsi": pd.to_numeric(d.Total, errors="coerce")}))
    return pd.concat(rows).dropna().drop_duplicates(["iso3", "year"]).pivot(index="iso3", columns="year", values="fsi")


def run_origins(long, gp_mode="full", drop=()):
    # mirror backtest.py: pillars marked backtest: false (no early data) stay out
    skip = {i for i, v in score.IND.items() if score.PILLARS[v["pillar"]].get("backtest") is False}
    long = long[~long.indicator.isin(skip)]
    gp_full = score.goalposts(long)
    out = []
    keep_ind = {k: v for k, v in score.IND.items() if k not in drop}
    saved = score.IND
    score.IND = keep_ind
    try:
        for T in ORIGINS:
            gp = gp_full if gp_mode == "full" else goalposts_upto(long, T, gp_full)
            snap, C, imp, meta, _ = score.build(T, official=False, long=long, gp=gp)
            pil, comb = score.point_estimate(imp)
            ev_f = bt.events(long, T, T + bt.WINDOW).reindex(imp.scored)
            ev_p = bt.events(long, T - bt.WINDOW, T).reindex(imp.scored)
            d = pd.concat([pil, comb], axis=1)
            d["T"] = T
            for c in ev_f.columns:
                d[f"y_{c}"] = ev_f[c].astype(float)
                d[f"p_{c}"] = ev_p[c].astype(float)
            d["coverage_obs"] = imp.observed.mean(axis=1)
            out.append(d)
    finally:
        score.IND = saved
    D = pd.concat(out)
    D.index.name = "iso3"
    return D.reset_index().set_index(["iso3", "T"])


def main():
    long = score.load_long()
    res = {}

    # ---------- 1. baseline re-run and onset AUC
    D = run_origins(long)
    D["past_any"] = D[[f"p_{e}" for e in EV]].max(axis=1)
    res["n"] = int(len(D))
    res["auc_all"] = auc(D.y_any, -D.S)
    on = D[D.past_any == 0]
    res["onset"] = {"n": int(len(on)), "event_rate": round(float(on.y_any.mean()), 3), "auc_S": auc(on.y_any, -on.S),
                    "auc_F": auc(on.y_any, -on.F)}
    res["onset_by_event"] = {}
    for e in EV:
        sub = D[D[f"p_{e}"] == 0]
        res["onset_by_event"][e] = {"n": int(len(sub)), "rate": round(float(sub[f"y_{e}"].mean()), 3), "auc_S": auc(sub[f"y_{e}"], -sub.S)}
    res["event_mix"] = {e: round(float(D[f"y_{e}"].mean()), 3) for e in EV}
    res["event_mix_only_this"] = {e: int(((D[f"y_{e}"] == 1) & (D[[f"y_{x}" for x in EV if x != e]].sum(axis=1) == 0)).sum()) for e in EV}
    # pillar-by-pillar AUC and best single pillar
    res["auc_by_pillar"] = {p: auc(D.y_any, -D[p]) for p in score.S_PILLARS + score.F_PILLARS}
    res["auc_by_pillar_onset"] = {p: auc(on.y_any, -on[p]) for p in score.S_PILLARS + score.F_PILLARS}
    res["auc_by_origin"] = {int(T): auc(g.y_any, -g.S) for T, g in D.groupby(level="T")}
    res["coverage_by_origin"] = {int(T): round(float(g.coverage_obs.mean()), 3) for T, g in D.groupby(level="T")}

    # how many of the index's indicators exist at all at each origin (the backtest checks a reduced index)
    obs = long[(long.kind == "obs") & long.indicator.isin(score.IND)]
    res["indicators_available_by_origin"] = {T: int(obs[(obs.year <= T) & (obs.year >= T - score.STALE)].indicator.nunique()) for T in ORIGINS}
    res["indicators_total"] = len(score.IND)
    # discrimination within income terciles (does S say more than "poor countries are riskier"?)
    gdp_all = bt.series(long, "_gdp_pc_const")
    D["log_gdp"] = [np.log(gdp_all.at[i, T]) if i in gdp_all.index and T in gdp_all.columns else np.nan for i, T in D.index]
    D["gdp_tercile"] = D.groupby(level="T").log_gdp.transform(lambda x: pd.qcut(x, 3, labels=False))
    res["auc_within_income_tercile"] = {int(k): {"n": int(len(g)), "rate": round(float(g.y_any.mean()), 3), "auc_S": auc(g.y_any, -g.S)}
                                        for k, g in D.groupby("gdp_tercile")}
    # income collapses that are only the 2020 pandemic year
    g = bt.series(long, "_gdp_pc_const")
    below = g.lt(g.cummax(axis=1) * 0.8)
    cols_ex = [c for c in below.columns if c not in (2020, 2021)]
    n_ic, n_ic_ex = 0, 0
    for (i, T), r in D.iterrows():
        if r.y_income_collapse == 1:
            n_ic += 1
            yrs = [c for c in cols_ex if T < c <= T + bt.WINDOW]
            n_ic_ex += int(i in below.index and below.loc[i, yrs].any())
    res["income_collapse_count"] = n_ic
    res["income_collapse_count_excl_2020_21"] = n_ic_ex
    # out-of-sample: is S better than F as the add-on to past events + income?
    from sklearn.linear_model import LogisticRegression
    def loo(cols):
        X = D.dropna(subset=cols + ["y_any"])
        pr = pd.Series(index=X.index, dtype=float)
        for T in ORIGINS:
            tr, te = X[X.index.get_level_values("T") != T], X[X.index.get_level_values("T") == T]
            pr.loc[te.index] = LogisticRegression().fit(tr[cols], tr.y_any).predict_proba(te[cols])[:, 1]
        return {"auc": round(float(roc_auc_score(X.y_any, pr)), 3), "brier": round(float(((pr - X.y_any) ** 2).mean()), 4)}
    res["loo"] = {k: loo(v) for k, v in {"gdp+past": ["log_gdp", "past_any"], "gdp+past+S": ["log_gdp", "past_any", "S"],
                                          "gdp+past+F": ["log_gdp", "past_any", "F"], "gdp+past+S+F": ["log_gdp", "past_any", "S", "F"],
                                          "gdp+past+S1+S2+S3": ["log_gdp", "past_any", "S1", "S2", "S3"],
                                          "gdp+past+all S pillars": ["log_gdp", "past_any"] + score.S_PILLARS}.items()}
    # longer horizon: 20-year window from 2000 and 2005 (closest the data allow to the index's 25-year claim)
    l20 = []
    for T in [2000, 2005]:
        e = bt.events(long, T, T + 20)
        g = D.xs(T, level="T")
        l20.append(pd.DataFrame({"S": g.S, "y": e["any"].reindex(g.index).astype(float),
                                 "y_conf": e["conflict"].reindex(g.index).astype(float)}))
    L = pd.concat(l20)
    res["auc_20y"] = {"n": int(len(L)), "rate": round(float(L.y.mean()), 3), "auc_S": auc(L.y, -L.S), "auc_S_conflict": auc(L.y_conf, -L.S)}

    # simple single-indicator baselines at each origin
    def ind_at(ind, T):
        s = long[(long.indicator == ind) & (long.kind == "obs") & (long.year <= T) & (long.year >= T - 5)]
        return s.sort_values("year").groupby("iso3").value.last()
    base = []
    for T in ORIGINS:
        b = pd.DataFrame({"wgi_ps": ind_at("wgi_political_stability", T), "gdp": ind_at("_gdp_pc_const", T)})
        b["T"] = T
        base.append(b)
    B = pd.concat(base).reset_index().rename(columns={"index": "iso3"}).set_index(["iso3", "T"])
    J = D.join(B)
    res["auc_wgi_political_stability_alone"] = auc(J.y_any, -J.wgi_ps)
    res["auc_wgi_political_stability_onset"] = auc(J[J.past_any == 0].y_any, -J[J.past_any == 0].wgi_ps)

    # FSI as an external competitor, origins 2010 and 2015 (FSI starts 2006)
    try:
        fsi = fsi_panel()
        comp = {}
        for T in [2010, 2015]:
            g = D.xs(T, level="T").join(fsi[T].rename("fsi"), how="inner").dropna(subset=["fsi"])
            o = g[g.past_any == 0]
            comp[T] = {"n": int(len(g)), "auc_S": auc(g.y_any, -g.S), "auc_FSI": auc(g.y_any, g.fsi),
                       "n_onset": int(len(o)), "auc_S_onset": auc(o.y_any, -o.S), "auc_FSI_onset": auc(o.y_any, o.fsi)}
        res["vs_fsi"] = comp
    except Exception as ex:  # pragma: no cover
        res["vs_fsi"] = str(ex)

    # country-cluster bootstrap: 95% intervals (country-origins of one country are not independent)
    rng = np.random.default_rng(1)
    isos = D.index.get_level_values("iso3").unique()
    boot = {"S": [], "S_onset": [], "S_minus_F": [], "S_minus_wgi_ps": []}
    Jb = J.copy()
    for _ in range(500):
        pick = rng.choice(isos, len(isos))
        b = pd.concat([Jb.xs(i, level="iso3", drop_level=False) for i in pick])
        o = b[b.past_any == 0]
        a_s, a_f, a_w = auc(b.y_any, -b.S), auc(b.y_any, -b.F), auc(b.y_any, -b.wgi_ps)
        boot["S"].append(a_s)
        boot["S_onset"].append(auc(o.y_any, -o.S))
        boot["S_minus_F"].append(a_s - a_f)
        boot["S_minus_wgi_ps"].append(a_s - a_w)
    res["bootstrap_95"] = {k: [round(float(np.nanpercentile([x for x in v if x is not None], q)), 3) for q in (2.5, 97.5)] for k, v in boot.items()}
    res["auc_F_all"] = auc(D.y_any, -D.F)

    # ---------- 2. leakage probes
    Dg = run_origins(long, gp_mode="upto")
    res["auc_goalposts_upto_T"] = auc(Dg.y_any, -Dg.S)
    Dna = run_origins(long, drop=("autocratisation_episode",))
    res["auc_without_ert_episode"] = auc(Dna.y_any, -Dna.S)
    res["auc_autocratisation_with_ert"] = auc(D.y_autocratisation, -D.S)
    res["auc_autocratisation_without_ert"] = auc(Dna.y_autocratisation, -Dna.S)

    # ---------- 4. today's scores vs benchmarks
    S = pd.read_parquet(score.OUT / "scores.parquet").set_index("iso3")
    hdr = pd.read_csv(RAW / "undp_hdr/HDR26_Composite_indices_complete_time_series.csv", encoding="latin1").set_index("iso3")
    hdi_col = max([c for c in hdr.columns if re.fullmatch(r"hdi_\d{4}", c) and hdr[c].notna().sum() > 150])
    leg = pd.read_excel(RAW / "legatum/Legatum_Prosperity_Index_2026_Data_Sheet.xlsx", sheet_name="scores").set_index("Iso 3")
    sdg = pd.read_excel(RAW / "sdg_index/SDR2026-database.xlsx", sheet_name="Overview")
    sdg["iso3"] = to_iso(sdg.country)
    sdg = sdg.dropna(subset=["iso3"]).drop_duplicates("iso3").set_index("iso3")["2026 SDG Index Score"]
    lng = long[long.indicator.isin(["_fsi", "_inform_risk"])]
    fsi23 = lng[lng.indicator == "_fsi"].set_index("iso3").value
    inf = lng[lng.indicator == "_inform_risk"].sort_values("year").groupby("iso3").value.last()
    bm = pd.DataFrame({"S": S.S, "F": S.F, "FP": S.FP, "HDI": hdr[hdi_col], "Legatum": leg["Prosperity Index"],
                       "SDG": sdg, "neg_FSI": -fsi23, "neg_INFORM": -inf}).dropna(subset=["S"])
    res["hdi_year"] = hdi_col
    res["rho"] = {f"{a}~{b}": round(float(spearmanr(bm[a], bm[b], nan_policy="omit")[0]), 3)
                  for a, b in [("S", "neg_FSI"), ("S", "neg_INFORM"), ("F", "HDI"), ("F", "Legatum"), ("F", "SDG"),
                               ("FP", "HDI"), ("FP", "Legatum"), ("S", "F"), ("S", "HDI")]}
    rk = bm.rank(ascending=False)
    n = len(bm)
    def gaps(a, b, k=12):
        g = (rk[a] - rk[b]).dropna()
        out = []
        for iso in list(g.sort_values().index[:k]) + list(g.sort_values().index[-k:]):
            out.append({"iso3": iso, "name": S.at[iso, "name"], f"{a}_rank": int(rk.at[iso, a]), f"{b}_rank": int(rk.at[iso, b]),
                        "S": round(S.at[iso, "S"], 1), "F": round(S.at[iso, "F"], 1)})
        return out
    res["gaps_S_vs_FSI"] = gaps("S", "neg_FSI")
    res["gaps_F_vs_HDI"] = gaps("F", "HDI")
    focus = ["USA", "CHN", "RUS", "UKR", "ISR", "IND", "BRA", "NLD", "SGP", "ARE", "SAU", "QAT", "TUR", "IRN", "VEN", "JPN", "KOR", "NGA", "ETH", "BGD", "MEX", "ARG", "EGY", "PAK"]
    res["focus"] = S.loc[[c for c in focus if c in S.index], ["name", "S", "F", "FP", "S_rank", "F_rank", "FP_rank"] + score.S_PILLARS + score.F_PILLARS].round(1).reset_index().to_dict(orient="records")
    res["S_n"] = n

    # ---------- 5. sensitivity of today's ranks
    snap, C, imp, meta, gp = score.build(2025, True, long)
    w = json.load(open(score.OUT / "backtest.json"))["weights"]
    wS = dict(w["S"])  # pillar -> weight; pillars missing from the backtest weigh 1
    wSa = np.array([wS.get(p, 1.0) for p in score.S_PILLARS])
    pil, base_c = score.point_estimate(imp, wS=wS)
    def rank(s):
        return s.rank(ascending=False)
    def compare(c, key="FP"):
        r0, r1 = rank(base_c[key]), rank(c[key])
        d = (r0 - r1).abs()
        return {"rho": round(float(spearmanr(r0, r1)[0]), 3), "median_abs_shift": float(d.median()), "max_shift": float(d.max()),
                "biggest_mover": meta.at[d.idxmax(), "name"]}
    sens = {}
    sens["equal_S_weights"] = compare(score.combine(pil, None, None, -2.0), "S")
    sens["p=0_geometric_S"] = compare(score.combine(pil, wS, None, 0.0), "S")
    sens["p=1_arithmetic_S"] = compare(score.combine(pil, wS, None, 1.0), "S")
    sens["p=-10_near_min_S"] = compare(score.combine(pil, wS, None, -10.0), "S")
    pil_lvl, _ = score.point_estimate(imp, level_share=1.0, wS=wS)
    sens["level_only_FP"] = compare(score.combine(pil_lvl, wS, None, -2.0), "FP")
    pil_prj, _ = score.point_estimate(imp, level_share=0.0, wS=wS)
    sens["projection_only_FP"] = compare(score.combine(pil_prj, wS, None, -2.0), "FP")
    drops = {}
    for p in score.S_PILLARS:
        keep = [q for q in score.S_PILLARS if q != p]
        S2 = score.power_mean(score.floored(pil[keep]).values, wSa[[score.S_PILLARS.index(q) for q in keep]], -2.0)
        r0, r1 = rank(base_c.S), rank(pd.Series(S2, index=pil.index))
        d = (r0 - r1).abs()
        drops[p] = {"rho": round(float(spearmanr(r0, r1)[0]), 3), "median_abs_shift": float(d.median()), "max_shift": float(d.max()),
                    "biggest_mover": meta.at[d.idxmax(), "name"]}
    for p in score.F_PILLARS:
        keep = [q for q in score.F_PILLARS if q != p]
        F2 = score.power_mean(score.floored(pil[keep]).values, np.ones(len(keep)), 0.0)
        r0, r1 = rank(base_c.F), rank(pd.Series(F2, index=pil.index))
        d = (r0 - r1).abs()
        drops[p] = {"rho": round(float(spearmanr(r0, r1)[0]), 3), "median_abs_shift": float(d.median()), "max_shift": float(d.max()),
                    "biggest_mover": meta.at[d.idxmax(), "name"]}
    sens["drop_one_pillar"] = drops
    # pillar inter-correlation: how many independent dimensions are there?
    cm = pil.corr(method="spearman")
    ev = np.linalg.eigvalsh(pil.rank().corr().values)[::-1]
    sens["pillar_corr_mean_S"] = round(float(cm.loc[score.S_PILLARS, score.S_PILLARS].values[np.triu_indices(len(score.S_PILLARS), 1)].mean()), 3)
    sens["pillar_corr_mean_F"] = round(float(cm.loc[score.F_PILLARS, score.F_PILLARS].values[np.triu_indices(len(score.F_PILLARS), 1)].mean()), 3)
    sens["first_pc_share"] = round(float(ev[0] / ev.sum()), 3)
    sens["pillar_corr"] = cm.round(2).to_dict()
    # imputation share per pillar
    pill = pd.Series({i: score.IND[i]["pillar"] for i in imp.observed.columns})
    sens["imputed_share_by_pillar"] = {p: round(float(1 - imp.observed[pill.index[pill == p]].values.mean()), 3) for p in score.PILLARS}
    # stale data: share of current values older than 2022
    sy = snap.dropna(subset=["raw_year"])
    sens["stale_share_by_indicator"] = {i: round(float((g.raw_year < 2022).mean()), 2) for i, g in sy.groupby("indicator") if (g.raw_year < 2022).mean() > 0.2}
    res["sensitivity"] = sens

    json.dump(res, open(score.OUT / "evaluation.json", "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in res.items() if k not in ("focus",)}, indent=1, default=float))


if __name__ == "__main__":
    main()
