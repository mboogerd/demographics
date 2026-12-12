"""Step 1b of the future prospects index: external security from allies and rivals (pillar S9).

The idea: a country is safer when strong, close partners that will themselves survive and
flourish stand behind it, and less safe when strong, close rivals with good prospects stand
against it. For every country i and year y:

    R[j, i]   how country j stands toward i, from -1 (hostile) to +1 (committed ally)
    W[i, j]   how much j's stance can matter to i = power_j x closeness_ij
    Q[j]      j's own future prospects (FP / 100 from the index without this pillar)

    allies    A_i = sum_j W[i, j] * max(R[j, i], 0) * Q[j]
    rivals    T_i = sum_j W[i, j] * max(-R[j, i], 0) * Q[j]
    balance   B_i = (own_i + A_i) / (own_i + A_i + T_i),  own_i = power_i * Q[i]

Relation R (history, every year 1995-2025):
    0.6 x formal pact (ATOP 5.1: defence pact = 1, other pact = 0.5; ATOP ends in 2018, so 2018 is
          carried forward and the NATO accessions of North Macedonia 2020, Finland 2023 and Sweden 2024 added)
  + 0.4 x UN General Assembly voting affinity (Bailey, Strezhnev & Voeten ideal-point distance,
          tanh of the distance below that year's median, in SDs; disagreement counts a quarter,
          because voting apart is weak evidence of rivalry)
  - recent interstate war (UCDP/PRIO armed conflict, type 2; -1 in the year, fading to 0 over 10 years)
  clipped to [-1, 1].
Relation R (latest year, 2025): the history value blended 50/50 with the Jev country-relations
    survey (web/relations/data/jev-v1.js, robustness of j toward i rescaled to [-1, 1]). Jev is
    directed (how j sees i), the history parts are symmetric.

Power = mean of the country's share of world GDP (PPP, WDI) and of world military spending
(SIPRI, constant US$). Closeness = the larger of
    geography  exp(-border distance / reach_j), reach_j = 1,500 km x (1 + 9 x power_j / max power),
               so great powers bear on countries far away
    trade      bilateral goods trade as a share of i's total (IMF IMTS), full weight at 15%.

Q is circular (the index needs S9, S9 needs the index), so it is computed once from the index
*without* S9: as of 2000, 2005, 2010, 2015, 2020 in backtest mode (no AI pillars, no published
projections) and for 2025 with everything. A year uses the latest Q at or before it. Countries
the index cannot score (e.g. Taiwan, North Korea) get Q = 0.5.

Appends three indicators (net_allies, net_rivals, net_balance) to indicators_long.parquet and
writes data/derived/prospects/network_detail.parquet (top partners and rivals per country, for
checks). Run after index/extract.py:  python index/network.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import score

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
OUT = ROOT / "data/derived/prospects"
ISO = score.UNIVERSE.iso3.tolist()
N = len(ISO)
IX = {c: k for k, c in enumerate(ISO)}
YEARS = list(range(1995, 2026))
NET = ["net_allies", "net_rivals", "net_balance"]
NATO_2018 = ["ALB", "BEL", "BGR", "CAN", "HRV", "CZE", "DNK", "EST", "FRA", "DEU", "GRC", "HUN", "ISL", "ITA",
             "LVA", "LTU", "LUX", "MNE", "NLD", "NOR", "POL", "PRT", "ROU", "SVK", "SVN", "ESP", "TUR", "GBR", "USA"]
NATO_JOIN = {"MKD": 2020, "FIN": 2023, "SWE": 2024}
REACH_KM, REACH_MULT, TRADE_FULL = 1500.0, 9.0, 0.15
W_PACT, W_UN = 0.6, 0.4
UN_NEG = 0.25  # voting against each other is weak evidence of rivalry: count a quarter of it
JEV_SHARE = 0.5
Q_ORIGINS = [2000, 2005, 2010, 2015, 2020]


def mat():
    return np.zeros((N, N))


def cow_to_iso() -> dict[int, str]:
    ip = pd.read_csv(RAW / "un_votes/IdealpointestimatesFP_2026FP.csv", usecols=["ccode", "iso3c"]).dropna()
    m = dict(zip(ip.ccode.astype(int), ip.iso3c))
    m.update({260: "DEU", 255: "DEU", 345: "SRB", 347: "XKX", 316: "CZE", 678: "YEM", 817: "VNM", 816: "VNM",
              713: "TWN", 626: "SSD", 525: "SSD", 340: "SRB", 341: "MNE"})
    return m


def gw_to_iso() -> dict[int, str]:
    m = cow_to_iso()
    m.update({678: "YEM", 340: "SRB", 341: "MNE", 347: "XKX", 626: "SSD", 625: "SDN", 816: "VNM", 713: "TWN"})
    return m


# ---------------------------------------------------------------- relations

def pacts() -> dict[int, np.ndarray]:
    import zipfile
    z = zipfile.ZipFile(RAW / "atop/atop_5.1__.csv_.zip")
    name = next(n for n in z.namelist() if n.endswith("atop5_1ddyr_NNA.csv"))
    a = pd.read_csv(z.open(name), usecols=["year", "stateA", "stateB", "defense", "offense", "neutral", "nonagg", "consul"])
    a = a[a.year >= YEARS[0]]
    cm = cow_to_iso()
    a["i"], a["j"] = a.stateA.map(cm).map(IX), a.stateB.map(cm).map(IX)
    a = a.dropna(subset=["i", "j"])
    a["v"] = np.where(a.defense == 1, 1.0, np.where(a[["offense", "neutral", "nonagg", "consul"]].sum(1) > 0, 0.5, 0.0))
    out = {}
    for y in YEARS:
        g = a[a.year == min(y, 2018)]
        M = mat()
        np.maximum.at(M, (g.i.astype(int).values, g.j.astype(int).values), g.v.values)
        M = np.maximum(M, M.T)
        if y > 2018:  # NATO enlargement after ATOP's last year
            members = NATO_2018 + [c for c, yy in NATO_JOIN.items() if y >= yy]
            k = [IX[c] for c in members]
            M[np.ix_(k, k)] = 1.0
        np.fill_diagonal(M, 0)
        out[y] = M
    return out


def un_affinity() -> dict[int, np.ndarray]:
    f = RAW / "_net/un_dyads.csv"
    if not f.exists():  # condense the 74 MB dyad file once
        d = pd.read_csv(RAW / "un_votes/IdealPointDyads1946-2025.csv", usecols=["iso3c1", "iso3c2", "year", "AbsIdealDiff"])
        d = d[d.year >= 1990].dropna().rename(columns={"iso3c1": "a", "iso3c2": "b", "AbsIdealDiff": "d"})
        f.parent.mkdir(exist_ok=True)
        d.to_csv(f, index=False)
    d = pd.read_csv(f)
    d = d[d.a.isin(IX) & d.b.isin(IX)]
    out, last = {}, None
    for y in YEARS:
        g = d[d.year == y]
        if g.empty:
            out[y] = last
            continue
        u = np.tanh((g.d.median() - g.d) / g.d.std())
        M = np.full((N, N), np.nan)
        M[g.a.map(IX).values, g.b.map(IX).values] = u.values
        M = np.where(np.isnan(M), M.T, M)
        if last is not None:  # carry a pair forward when it is missing this year (absences, new members)
            M = np.where(np.isnan(M), last, M)
        np.fill_diagonal(M, np.nan)
        out[y] = last = M
    return out


def wars() -> dict[int, np.ndarray]:
    import zipfile
    z = zipfile.ZipFile(RAW / "ucdp/ucdp-prio-acd-261-csv.zip")
    a = pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith(".csv"))))
    a = a[(a.type_of_conflict == 2) & (a.year >= YEARS[0] - 10)]
    gm = gw_to_iso()

    def side(*cols):
        return lambda r: {gm.get(int(x)) for c in cols for x in str(r[c]).replace(" ", "").split(",") if x not in ("", "nan")} - {None}
    last = {}
    for _, r in a.iterrows():
        for x in side("gwno_a", "gwno_a_2nd")(r):
            for y in side("gwno_b", "gwno_b_2nd")(r):
                if x in IX and y in IX:
                    for p in [(x, y), (y, x)]:
                        last.setdefault(p, []).append(r.year)
    out = {}
    for y in YEARS:
        M = mat()
        for (x, z_), yrs in last.items():
            past = [t for t in yrs if t <= y]
            if past:
                M[IX[x], IX[z_]] = max(0.0, 1 - (y - max(past)) / 10)
        out[y] = M
    return out


def jev() -> np.ndarray:
    js = (ROOT / "web/relations/data/jev-v1.js").read_text()
    d = json.loads(js[js.index("=") + 1:].strip().rstrip(";"))
    iso = [c["iso3"] for c in d["countries"]]
    key = next(k for k, v in d["dimensions"].items() if v == "robustness")
    R = np.array(d["matrix"][key], dtype=float) / 100  # [rater][target]
    M = np.full((N, N), np.nan)
    k = [IX.get(c) for c in iso]
    ok = [n for n, v in enumerate(k) if v is not None]
    M[np.ix_([k[n] for n in ok], [k[n] for n in ok])] = 2 * (R[np.ix_(ok, ok)] - 0.5)
    return M  # M[j, i] = how j stands toward i


# ---------------------------------------------------------------- weights

def power(long: pd.DataFrame) -> dict[int, np.ndarray]:
    w = pd.read_parquet(RAW.parent / "parquet/wdi.parquet")
    g = w[w.indicator == "NY.GDP.MKTP.PP.KD"].pivot_table(index="iso3", columns="year", values="value")
    x = pd.read_excel(RAW / "sipri_milex/SIPRI-Milex-data-1949-2025.xlsx", sheet_name="Constant (2024) US$", header=5)
    x = x.rename(columns={x.columns[0]: "country"}).dropna(subset=["country"])
    import country_converter as coco
    x["iso3"] = coco.convert(x.country.tolist(), to="ISO3", not_found=None)
    x = x[x.iso3.isin(IX)].set_index("iso3")
    x = x[[c for c in x.columns if isinstance(c, int)]].apply(pd.to_numeric, errors="coerce")
    x = x[~x.index.duplicated()]
    out = {}
    for y in YEARS:
        gy = g.reindex(ISO)[[c for c in g.columns if c <= y]].ffill(axis=1).iloc[:, -1] if y >= g.columns.min() else pd.Series(np.nan, ISO)
        my = x.reindex(ISO)[[c for c in x.columns if y - 5 <= c <= y]].ffill(axis=1).iloc[:, -1]
        gs, ms = gy / gy.sum(), my / my.sum()
        ratio = (gs / ms).replace([np.inf, 0], np.nan).median()
        gs = gs.fillna(ms * ratio)  # e.g. Taiwan has no WDI GDP
        ms = ms.fillna(gs)
        out[y] = (0.5 * gs + 0.5 * ms).fillna(0).values
    return out


def distances() -> np.ndarray:
    d = pd.read_csv(ROOT / "index/country_distances.csv.gz")
    D = np.full((N, N), 20000.0)
    d = d[d.a.isin(IX) & d.b.isin(IX)]
    D[d.a.map(IX), d.b.map(IX)] = d.border_km
    D[d.b.map(IX), d.a.map(IX)] = d.border_km
    np.fill_diagonal(D, 0)
    return D


def trade_share() -> dict[int, np.ndarray]:
    f = RAW / "_net/trade_x.csv"
    if not f.exists():
        it = pd.read_csv(RAW / "imf_dots_cpis/imf_imts_annual.csv", usecols=["COUNTRY", "INDICATOR", "COUNTERPART_COUNTRY", "TIME_PERIOD", "OBS_VALUE"], chunksize=1_000_000)
        parts = [c[(c.INDICATOR == "XG_FOB_USD") & (c.TIME_PERIOD >= 1995)].drop(columns="INDICATOR") for c in it]
        f.parent.mkdir(exist_ok=True)
        pd.concat(parts).to_csv(f, index=False, header=False)
    t = pd.read_csv(f, header=None, names=["a", "b", "year", "v"])
    t = t[t.a.isin(IX) & t.b.isin(IX)]
    out, last = {}, None
    for y in YEARS:
        g = t[t.year == y]
        if g.empty:
            out[y] = last
            continue
        X = mat()
        np.add.at(X, (g.a.map(IX).values, g.b.map(IX).values), g.v.values)
        B = X + X.T  # goods trade both ways (each side's reported exports)
        tot = B.sum(1, keepdims=True)
        out[y] = last = np.divide(B, tot, out=np.zeros_like(B), where=tot > 0)
    return out


# ---------------------------------------------------------------- prospects of others

def prospects_without_network(long: pd.DataFrame) -> dict[int, np.ndarray]:
    base = long[~long.indicator.isin(NET)]
    skip_ai = {i for i, v in score.IND.items() if score.PILLARS[v["pillar"]].get("backtest") is False}
    gp = score.goalposts(base)
    q = {}
    for T in Q_ORIGINS + [2025]:
        lt = base if T == 2025 else base[~base.indicator.isin(skip_ai)]
        print(f"  prospects as of {T} ...")
        _, _, imp, _, _ = score.build(T, official=(T == 2025), long=lt, gp=gp)
        _, comb = score.point_estimate(imp)
        q[T] = comb.FP.reindex(ISO).div(100).fillna(0.5).values
    return q


# ---------------------------------------------------------------- main

def main():
    saved_n = score.N_IMPUTE
    score.N_IMPUTE = 5
    long = pd.read_parquet(OUT / "indicators_long.parquet")
    long = long[~long.indicator.isin(NET)]
    print("relations ...")
    P, U, Wr, J = pacts(), un_affinity(), wars(), jev()
    PW, TS, D = power(long), trade_share(), distances()
    print("prospects of partners (index without S9) ...")
    Q = prospects_without_network(long)
    score.N_IMPUTE = saved_n
    rows, detail = [], []
    for y in YEARS:
        q = Q[max([t for t in Q if t <= y], default=Q_ORIGINS[0])]
        u = np.nan_to_num(U[y])
        R = W_PACT * P[y] + W_UN * np.where(u < 0, UN_NEG * u, u) - Wr[y]
        R = np.clip(R, -1, 1)  # symmetric: R[j, i] == R[i, j]
        if y == YEARS[-1]:
            R = np.where(np.isnan(J), R, (1 - JEV_SHARE) * R + JEV_SHARE * J)
        np.fill_diagonal(R, 0)
        pw = PW[y]
        reach = REACH_KM * (1 + REACH_MULT * pw / pw.max())
        geo = np.exp(-D / reach[None, :])           # [i, j]: j's reach toward i
        close = np.maximum(geo, np.minimum(1, (TS[y] if TS[y] is not None else 0) / TRADE_FULL))
        np.fill_diagonal(close, 0)
        W = close * pw[None, :]                     # [i, j]
        Rji = R.T                                   # [i, j] = how j stands toward i
        contrib_a = W * np.clip(Rji, 0, None) * q[None, :]
        contrib_t = W * np.clip(-Rji, 0, None) * q[None, :]
        A, T = contrib_a.sum(1), contrib_t.sum(1)
        own = pw * q
        B = (own + A) / (own + A + T)
        for k, c in enumerate(ISO):
            rows += [(c, "net_allies", y, A[k] * 100), (c, "net_rivals", y, T[k] * 100), (c, "net_balance", y, B[k] * 100)]
        if y == YEARS[-1]:
            for k, c in enumerate(ISO):
                ta, tt = np.argsort(-contrib_a[k])[:5], np.argsort(-contrib_t[k])[:5]
                detail.append({"iso3": c, "allies": A[k] * 100, "rivals": T[k] * 100, "balance": B[k] * 100,
                               "own": own[k] * 100, "power": pw[k] * 100,
                               "top_allies": ", ".join(f"{ISO[j]} {contrib_a[k, j] / max(A[k], 1e-12):.0%}" for j in ta if contrib_a[k, j] > 0),
                               "top_rivals": ", ".join(f"{ISO[j]} {contrib_t[k, j] / max(T[k], 1e-12):.0%}" for j in tt if contrib_t[k, j] > 0)})
    net = pd.DataFrame(rows, columns=["iso3", "indicator", "year", "value"]).assign(kind="obs")
    out = pd.concat([long, net[long.columns]], ignore_index=True)
    out.to_parquet(OUT / "indicators_long.parquet", index=False)
    pd.DataFrame(detail).to_parquet(OUT / "network_detail.parquet", index=False)
    print(f"added {len(net):,} rows ({', '.join(NET)}) for {YEARS[0]}-{YEARS[-1]}")


if __name__ == "__main__":
    main()
