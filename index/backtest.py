"""Step 3 of the future prospects index: rolling-origin backtest and weight tuning.

Rebuilds the index as of 2000, 2005, 2010 and 2015 using only values observed by then
(no published projections; trends extrapolated instead) and checks it against what
happened over the next 10 years.

    Survivability: did a major adverse event happen within 10 years?
      armed violence >= 1,000 deaths in a year (UCDP), successful coup (Powell & Thyne),
      inflation > 40% (WDI), life expectancy 2+ years below its previous peak outside 2020-22 (WDI),
      GDP per capita 20%+ below its previous peak (WDI). Autocratisation onsets (V-Dem ERT) and
      banking/currency crises (Reinhart-Rogoff) are scored separately, not in the main target.
      Metric: AUC. Baselines: "had an event in the previous 10 years" and GDP per capita.
    Flourishing: a composite of life expectancy, log GDP per capita, schooling and liberal democracy.
      Metric: does F predict the 10-year *change* in the composite beyond today's level?

Writes data/derived/prospects/backtest.json (read by the method doc and the site).
Run from the repo root:  python index/backtest.py
"""
from __future__ import annotations

import json
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import nnls
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

import score

score.N_IMPUTE = 5
ORIGINS = [2000, 2005, 2010, 2015]
WINDOW = 10


def series(long, ind):
    return long[(long.indicator == ind) & (long.kind == "obs")].pivot_table(index="iso3", columns="year", values="value")


def events(long: pd.DataFrame, a: int, b: int) -> pd.DataFrame:
    """Event flags for years a < y <= b."""
    yrs = lambda df: df[[c for c in df.columns if a < c <= b]]
    out = {}
    out["conflict"] = (yrs(series(long, "_conflict_deaths_annual")) >= 1000).any(axis=1)
    out["coup"] = (yrs(series(long, "_coup_success")) > 0).any(axis=1)
    ae = series(long, "autocratisation_episode")
    start = (ae.diff(axis=1) > 0)
    out["autocratisation"] = yrs(start).any(axis=1)
    fc = series(long, "_financial_crisis")
    out["banking_or_currency_crisis"] = yrs(fc).gt(0).any(axis=1)  # Reinhart-Rogoff, to 2016, 70 countries
    infl = series(long, "_inflation_wdi")
    out["high_inflation"] = (yrs(infl) > 40).any(axis=1)
    le = series(long, "_life_exp_wdi")
    drop = le.lt(le.cummax(axis=1) - 2)
    drop = drop[[c for c in drop.columns if c not in (2020, 2021, 2022)]]  # the pandemic hit every country at once
    out["life_exp_drop"] = yrs(drop).any(axis=1)
    g = series(long, "_gdp_pc_const")
    out["income_collapse"] = yrs(g.lt(g.cummax(axis=1) * 0.8)).any(axis=1)
    df = pd.DataFrame(out).fillna(False).astype(bool)
    # Catastrophic setback = the target; autocratisation and banking crises are reported separately
    df["any"] = df[["conflict", "coup", "high_inflation", "life_exp_drop", "income_collapse"]].any(axis=1)
    return df


def flourish_composite(long: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for ind, f in [("_life_exp_wdi", None), ("_gdp_pc_const", np.log), ("mean_years_schooling", None), ("vdem_libdem", None)]:
        s = series(long, ind)
        s = f(s) if f else s
        mu, sd = np.nanmean(s.values), np.nanstd(s.values)
        parts.append((s - mu) / sd)
    allc = sorted(set().union(*[p.columns for p in parts]))
    allr = sorted(set().union(*[p.index for p in parts]))
    stack = np.stack([p.reindex(index=allr, columns=allc).values for p in parts])
    return pd.DataFrame(np.nanmean(stack, 0), index=allr, columns=allc)


def auc(y, s):
    m = ~(pd.isna(y) | pd.isna(s))
    return float(roc_auc_score(y[m], s[m])) if m.sum() > 20 and y[m].nunique() == 2 else None


def main():
    long = score.load_long()
    gp = score.goalposts(long)
    # Pillars marked backtest: false (AI: no data before 2023) stay out of the backtest
    skip = {i for i, v in score.IND.items() if score.PILLARS[v["pillar"]].get("backtest") is False}
    long = long[~long.indicator.isin(skip)]
    comp = flourish_composite(long)
    gdp = series(long, "_gdp_pc_const")
    rows, pillars_all = [], []
    for T in ORIGINS:
        print(f"as of {T} ...")
        snap, C, imp, meta, _ = score.build(T, official=False, long=long, gp=gp)
        for ls in [0.4, 0.6, 0.8, 1.0]:
            pil, _ = score.point_estimate(imp, level_share=ls)
            pillars_all.append(pil.assign(T=T, level_share=ls))
        ev_f = events(long, T, T + WINDOW).reindex(imp.scored)
        ev_p = events(long, T - WINDOW, T).reindex(imp.scored)
        d = pd.DataFrame(index=imp.scored)
        d["T"] = T
        for c in ev_f.columns:
            d[f"y_{c}"] = ev_f[c].astype(float)
        d["past_any"] = ev_p["any"].astype(float)
        d["log_gdp"] = np.log(gdp.reindex(imp.scored)[T]) if T in gdp else np.nan
        d["comp_T"] = comp.reindex(imp.scored)[T]
        d["comp_T10"] = comp.reindex(imp.scored)[min(T + WINDOW, comp.columns.max())]
        d["n_scored"] = len(imp.scored)
        rows.append(d)
    D = pd.concat(rows)
    PIL = pd.concat(pillars_all)
    D.index.name = "iso3"
    PIL.index.name = "iso3"

    def evaluate(ls, p, wS=None, wF=None):
        P = PIL[PIL.level_share == ls].drop(columns="level_share").reset_index().set_index(["iso3", "T"])
        c = score.combine(P.drop(columns=[]), wS, wF, p)
        X = D.reset_index().set_index(["iso3", "T"]).join(c)
        X["dcomp"] = X.comp_T10 - X.comp_T
        # F skill beyond persistence: partial Spearman of F with the change, controlling for comp_T
        m = X[["F", "comp_T", "dcomp"]].dropna()
        rF = spearmanr(m.F - np.poly1d(np.polyfit(m.comp_T, m.F, 1))(m.comp_T), m.dcomp)[0]
        return X, auc(X.y_any, -X.S), rF

    grid = []
    for ls, p in product([0.4, 0.6, 0.8, 1.0], [0.0, -1.0, -2.0, -4.0]):
        _, aS, rF = evaluate(ls, p)
        grid.append({"level_share": ls, "p": p, "auc_S": aS, "partial_rho_F": rF})
    grid = pd.DataFrame(grid)
    print(grid.round(3).to_string())

    X, aS, rF = evaluate(0.6, -2.0)
    res = {"origins": ORIGINS, "window_years": WINDOW, "n_country_origins": int(len(X)),
           "event_rate": float(X.y_any.mean()),
           "auc": {"S": aS, "past_events": auc(X.y_any, X.past_any), "log_gdp_pc": auc(X.y_any, -X.log_gdp),
                   "FP": auc(X.y_any, -X.FP)},
           "auc_by_event": {c[2:]: auc(X[c], -X.S) for c in X.columns if c.startswith("y_") and c != "y_any"},
           "auc_by_origin": {int(T): auc(g.y_any, -g.S) for T, g in X.groupby(level="T")},
           "flourishing": {"rho_F_vs_future_level": float(spearmanr(X.F, X.comp_T10, nan_policy="omit")[0]),
                           "rho_persistence_vs_future_level": float(spearmanr(X.comp_T, X.comp_T10, nan_policy="omit")[0]),
                           "partial_rho_F_vs_change": rF},
           "grid": grid.to_dict(orient="records")}

    # Does S add to the persistence baseline? Leave-one-origin-out logistic models
    def loo(cols):
        pr = pd.Series(index=X.index, dtype=float)
        for T in ORIGINS:
            tr, te = X.xs(T, level="T", drop_level=False), None
            tr = X[X.index.get_level_values("T") != T].dropna(subset=cols + ["y_any"])
            te = X[X.index.get_level_values("T") == T].dropna(subset=cols)
            if len(te) == 0:
                continue
            mdl = LogisticRegression().fit(tr[cols], tr.y_any)
            pr.loc[te.index] = mdl.predict_proba(te[cols])[:, 1]
        m = pr.notna() & X.y_any.notna()
        return {"auc": float(roc_auc_score(X.y_any[m], pr[m])), "brier": float(((pr[m] - X.y_any[m]) ** 2).mean())}

    res["out_of_sample"] = {"past_events": loo(["past_any"]), "S": loo(["S"]), "past_events+S": loo(["past_any", "S"]),
                            "log_gdp+past_events": loo(["log_gdp", "past_any"]), "log_gdp+past_events+S": loo(["log_gdp", "past_any", "S"])}

    # Data-nudged pillar weights: non-negative fits, then a 50/50 blend with equal weights.
    # Pillars without data at the backtest origins (the AI pillars) keep their theory weight of 1.
    P = PIL[PIL.level_share == 0.6].drop(columns="level_share").reset_index().set_index(["iso3", "T"])
    SP = [q for q in score.S_PILLARS if q in P and P[q].notna().any()]
    FP_ = [q for q in score.F_PILLARS if q in P and P[q].notna().any()]
    J = X.join(P[SP + FP_], rsuffix="_p")
    col = lambda q: f"{q}_p" if f"{q}_p" in J else q
    Sx = J[[col(q) for q in SP]].dropna()
    y = J.loc[Sx.index, "y_any"]
    lr = LogisticRegression(C=0.5).fit((100 - Sx) / 100, y)
    wS_fit = np.clip(lr.coef_[0], 0, None)
    Fx = J[[col(q) for q in FP_] + ["comp_T", "dcomp"]].dropna()
    A = Fx[[col(q) for q in FP_]].values / 100
    resid = Fx.dcomp - np.poly1d(np.polyfit(Fx.comp_T, Fx.dcomp, 1))(Fx.comp_T)
    wF_fit, _ = nnls(np.column_stack([A - A.mean(0)]), resid.values - resid.values.mean())

    def blend(w, n):
        w = np.asarray(w, float)
        w = w / w.mean() if w.sum() > 0 else np.ones(n)
        return 0.5 * np.ones(n) + 0.5 * w

    wS, wF = blend(wS_fit, len(SP)), blend(wF_fit, len(FP_))
    # S5-S7 (food/water/energy, climate, demography) work over decades; a 10-year event backtest
    # cannot judge them, so they keep at least their theory weight.
    for i, q in enumerate(SP):
        if q in ("S5", "S6", "S7"):
            wS[i] = max(wS[i], 1.0)
    wS = wS / wS.mean()
    wS_final = {q: 1.0 for q in score.S_PILLARS} | dict(zip(SP, map(float, wS)))
    # F: only nudge if the fit clearly adds skill beyond persistence
    _, _, rF_eq = evaluate(0.6, -2.0)
    wF_try = dict(zip(FP_, map(float, wF / wF.mean())))
    _, _, rF_try = evaluate(0.6, -2.0, None, wF_try)
    wF_final = {q: 1.0 for q in score.F_PILLARS} | (wF_try if rF_try - rF_eq > 0.05 else {})
    _, aS2, rF2 = evaluate(0.6, -2.0, wS_final, wF_final)
    res["weights"] = {"S": wS_final, "F": wF_final,
                      "F_blend_candidate": wF_try, "partial_rho_F_candidate": rF_try,
                      "S_fit_raw": dict(zip(SP, map(float, wS_fit))), "F_fit_raw": dict(zip(FP_, map(float, wF_fit))),
                      "not_backtested": [q for q in score.PILLARS if q not in SP + FP_],
                      "auc_S_tuned": aS2, "partial_rho_F_tuned": rF2}
    # Spot checks: S rank percentile of hard cases as of 2005 and 2010
    spot = {}
    for T in [2005, 2010]:
        g = X.xs(T, level="T")
        pct = g.S.rank(pct=True)
        spot[T] = {iso: round(float(pct.get(iso, np.nan)) * 100) if iso in pct else None
                   for iso in ["VEN", "SYR", "LBY", "LKA", "ETH", "MMR", "AFG", "YEM", "UKR", "MLI"]}
    res["spot_checks_S_percentile"] = spot
    out = score.OUT / "backtest.json"
    json.dump(res, open(out, "w"), indent=2, default=float)
    print(json.dumps({k: v for k, v in res.items() if k != "grid"}, indent=2, default=float))


if __name__ == "__main__":
    main()
