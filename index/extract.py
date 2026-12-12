"""Step 1 of the future prospects index: read the raw sources in data/raw/ and write
one tidy long table of indicator values.

    data/raw/**  ->  data/derived/prospects/indicators_long.parquet
                     columns: iso3, indicator, year, value, kind
                     kind = "obs" (observed value for that year) or
                            "proj" (an official projection for that year, e.g. WPP 2050)

Indicator ids match index/indicators.yaml, which holds the metadata (pillar,
direction, transform, source, licence). This file only knows how to read each
source. Run from the repo root:  python index/extract.py
"""
from __future__ import annotations

import gzip
import json
import logging
import zipfile
from functools import lru_cache
from pathlib import Path

import country_converter as coco
import numpy as np
import pandas as pd

logging.getLogger("country_converter").setLevel(logging.ERROR)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PQ = ROOT / "data/parquet"
OUT = ROOT / "data/derived/prospects"
cc = coco.CountryConverter()

UNIVERSE = pd.read_csv(ROOT / "relations/countries.csv", dtype=str)
ISO3 = set(UNIVERSE.iso3)

rows: list[pd.DataFrame] = []


def add(ind: str, df: pd.DataFrame, kind: str = "obs") -> None:
    """df has columns iso3, year, value."""
    d = df[["iso3", "year", "value"]].copy()
    d["year"] = pd.to_numeric(d["year"], errors="coerce")
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    d = d.dropna()
    d = d[d.iso3.isin(ISO3) & (d.value > -999)]  # drop sentinel codes (-9999 = no data)
    d = d.groupby(["iso3", "year"], as_index=False)["value"].mean()
    d["year"] = d["year"].astype(int)
    d["indicator"], d["kind"] = ind, kind
    rows.append(d)
    print(f"  {ind:28s} {kind:4s} {d.iso3.nunique():3d} countries, {d.year.min()}-{d.year.max()}")


@lru_cache(maxsize=None)
def _name_to_iso(name: str, src: str = "regex") -> str | None:
    r = cc.convert(name, src=src, to="ISO3", not_found=None)
    return r if isinstance(r, str) and r in ISO3 else None


def to_iso(series: pd.Series, src: str = "regex") -> pd.Series:
    fixes = {"Kosovo": "XKX", "Taiwan": "TWN", "Yemen (North Yemen)": "YEM", "Serbia (Yugoslavia)": "SRB",
             "Russia (Soviet Union)": "RUS"}
    return series.astype(str).map(lambda n: fixes.get(n) or _name_to_iso(n, src))


def wide_years_to_long(df: pd.DataFrame, id_col: str) -> pd.DataFrame:
    years = [c for c in df.columns if str(c).isdigit()]
    return df.melt(id_vars=[id_col], value_vars=years, var_name="year", value_name="value").rename(columns={id_col: "iso3"})


# ---------------------------------------------------------------- WDI
print("WDI")
WDI = {
    "tax_revenue": "GC.TAX.TOTL.GD.ZS", "reserves_months": "FI.RES.TOTL.MO", "interest_pct_revenue": "GC.XPN.INTP.RV.ZS",
    "ext_debt_service": "DT.TDS.DECT.EX.ZS", "energy_imports": "EG.IMP.CONS.ZS", "undernourishment": "SN.ITK.DEFC.ZS",
    "gdp_pc_ppp": "NY.GDP.PCAP.PP.KD", "rd_spending": "GB.XPD.RSDV.GD.ZS", "pm25": "EN.ATM.PM25.MC.M3",
    "_oil_rents": "NY.GDP.PETR.RT.ZS", "_gas_rents": "NY.GDP.NGAS.RT.ZS", "_coal_rents": "NY.GDP.COAL.RT.ZS",
    "_pop": "SP.POP.TOTL", "_inflation_wdi": "FP.CPI.TOTL.ZG", "_gdp_pc_const": "NY.GDP.PCAP.KD",
    "_life_exp_wdi": "SP.DYN.LE00.IN",
    "homicide_rate": "VC.IHR.PSRC.P5", "coastal_exposure": "EN.POP.EL5M.ZS", "unemployment": "SL.UEM.TOTL.ZS",
    "poverty_rate": "SI.POV.DDAY", "_private_credit": "FS.AST.PRVT.GD.ZS",
    "_fuel_exports": "TX.VAL.FUEL.ZS.UN", "_ores_exports": "TX.VAL.MMTL.ZS.UN",
    "_svc_exports": "BX.GSR.NFSV.CD", "_cmcp_share": "BX.GSR.CMCP.ZS", "_gdp_usd": "NY.GDP.MKTP.CD",
}
wdi = pd.read_parquet(PQ / "wdi.parquet", filters=[("indicator", "in", list(WDI.values()))])
inv = {v: k for k, v in WDI.items()}
wdi["ind"] = wdi.indicator.map(inv)
for ind, d in wdi.groupby("ind"):
    if ind.startswith("_"):
        continue
    if ind == "coastal_exposure":
        # Low-elevation population is only estimated for 1990, 2000 and 2015; elevation is static,
        # so carry each estimate forward year by year until the next one (and from 2015 to the present)
        src = d.sort_values("year")
        d = pd.concat([src[src.year <= y].groupby("iso3").tail(1).assign(year=y) for y in range(1990, 2026)])
    add(ind, d)
rents = wdi[wdi.ind.isin(["_oil_rents", "_gas_rents", "_coal_rents"])].groupby(["iso3", "year"], as_index=False)["value"].sum()
add("fossil_rents", rents)
# Remotely deliverable service exports (ICT, finance, insurance, business services), % of GDP:
# the export model most exposed to AI substituting for offshored white-collar work
_w = wdi[wdi.ind.isin(["_svc_exports", "_cmcp_share", "_gdp_usd"])].pivot_table(index=["iso3", "year"], columns="ind", values="value").reset_index()
add("digital_service_exports", _w.assign(value=_w._cmcp_share / 100 * _w._svc_exports / _w._gdp_usd * 100))
# Credit boom: change in private credit to GDP over 5 years (percentage points; booms precede banking crises)
_c = wdi[wdi.ind == "_private_credit"].sort_values(["iso3", "year"])
_c = _c.assign(value=_c.groupby("iso3")["value"].transform(lambda s: s - s.shift(5)))
add("credit_boom", _c)
# Commodity export dependence: fuels plus ores and metals, % of merchandise exports
_x = wdi[wdi.ind.isin(["_fuel_exports", "_ores_exports"])].pivot_table(index=["iso3", "year"], columns="ind", values="value").reset_index()
add("commodity_exports", _x.assign(value=_x._fuel_exports.fillna(0) + _x._ores_exports.fillna(0)).dropna(subset=["_fuel_exports", "_ores_exports"], how="all"))
POP = wdi[wdi.ind == "_pop"][["iso3", "year", "value"]].rename(columns={"value": "pop"})
# Kept for the backtest targets (not index inputs)
for ind in ["_inflation_wdi", "_gdp_pc_const", "_life_exp_wdi"]:
    add(ind, wdi[wdi.ind == ind])

# ---------------------------------------------------------------- WGI
print("WGI")
for sheet, ind in [("pv", "wgi_political_stability"), ("ge", "wgi_gov_effectiveness"), ("rl", "wgi_rule_of_law"), ("cc", "wgi_control_corruption")]:
    d = pd.read_excel(RAW / "wgi/wgidataset_with_sourcedata-2026.xlsx", sheet_name=sheet)
    d = d.rename(columns={"Economy (code)": "iso3", "Year": "year", "Governance estimate (approx. -2.5 to +2.5)": "value"})
    add(ind, d)

# ---------------------------------------------------------------- V-Dem
print("V-Dem")
vd = pd.read_parquet(PQ / "vdem.parquet", columns=["country_text_id", "year", "v2x_libdem", "v2x_corr", "v2x_polyarchy",
                                                   "v2x_neopat", "v2x_clphy", "v2cagenmob"])
vd = vd.rename(columns={"country_text_id": "iso3"})
vd["iso3"] = vd.iso3.replace({"PSG": "PSE", "PSE": "PSE", "SML": None, "ZZB": None})
add("vdem_libdem", vd.rename(columns={"v2x_libdem": "value"}))
add("vdem_corruption", vd.rename(columns={"v2x_corr": "value"}))
# Distance of electoral democracy from the risky middle: 0 = most "anocratic", 1 = fully consolidated either way
add("regime_consolidation", vd.assign(value=(vd.v2x_polyarchy - 0.5).abs() * 2))
# Personalist rule (succession risk), repression and mass mobilisation
add("personalism", vd.rename(columns={"v2x_neopat": "value"}))
add("freedom_from_repression", vd.rename(columns={"v2x_clphy": "value"}))
add("mass_mobilisation", vd.rename(columns={"v2cagenmob": "value"}))

ert = pd.read_csv(RAW / "vdem_ert/ert.csv", usecols=["country_text_id", "year", "aut_ep"])
add("autocratisation_episode", ert.rename(columns={"country_text_id": "iso3", "aut_ep": "value"}))

# ---------------------------------------------------------------- Conflict (UCDP)
print("UCDP")
z = zipfile.ZipFile(RAW / "ucdp/organizedviolencecy-261-csv.zip")
ov = pd.read_csv(z.open(z.namelist()[0]))
ov["iso3"] = to_iso(ov.country)
ov["deaths"] = ov[["sb_total_deaths_best", "ns_total_deaths_best", "os_total_deaths_best"]].fillna(0).sum(axis=1)
ov = ov.groupby(["iso3", "year"], as_index=False)["deaths"].sum()
# Fill zero for country-years UCDP covers (1989+) but lists no violence
grid = pd.MultiIndex.from_product([sorted(ISO3), range(1989, int(ov.year.max()) + 1)], names=["iso3", "year"]).to_frame(index=False)
ov = grid.merge(ov, how="left").fillna({"deaths": 0}).merge(POP, how="left").sort_values(["iso3", "year"])
ov["pop"] = ov.groupby("iso3")["pop"].transform(lambda s: s.ffill().bfill())
ov["dpc"] = ov.deaths / ov["pop"] * 1e5
ov["value"] = ov.groupby("iso3")["dpc"].transform(lambda s: s.rolling(5, min_periods=1).mean())
add("conflict_deaths", ov.dropna(subset=["pop"]))
add("_conflict_deaths_annual", ov.dropna(subset=["pop"]).assign(value=lambda d: d.deaths))  # target

# ViEWS forecasts: sum of predicted fatalities over the forecast window, per 100k
vw = pd.DataFrame(json.load(open(RAW / "views/fatalities003_2026_10_t01_cm.json")))
vw = vw.groupby("isoab", as_index=False)["main_mean"].sum().rename(columns={"isoab": "iso3"})
vw = vw.merge(POP[POP.year == POP.year.max()][["iso3", "pop"]], how="left")
vw["value"], vw["year"] = vw.main_mean / vw["pop"] * 1e5, 2026
add("views_forecast", vw.dropna(), kind="proj")

# GPI indicators: neighbouring-country relations and militarisation (1 = best, 5 = worst)
gpi = pd.concat([pd.read_csv(p, encoding="latin1") for p in sorted((RAW / "gpi").glob("GPI_2026_*.csv"))])
gpi = gpi[gpi.index_rela >= 1]  # GPI scores run 1-5; -1 marks missing
add("gpi_neighbours", gpi.rename(columns={"code": "iso3", "index_rela": "value"}))

# ---------------------------------------------------------------- Coups and leader exits
print("Coups")
pt = pd.read_csv(RAW / "powell_thyne/pt_20260829.csv")
pt["iso3"] = to_iso(pt.country)
pt_y = pt.groupby(["iso3", "year"]).size().rename("n").reset_index()
g = pd.MultiIndex.from_product([sorted(ISO3), range(1950, 2027)], names=["iso3", "year"]).to_frame(index=False)
g = g.merge(pt_y, how="left").fillna({"n": 0}).sort_values(["iso3", "year"])
g["value"] = g.groupby("iso3")["n"].transform(lambda s: s.rolling(15, min_periods=1).sum())
add("coups_15y", g)
add("_coup_events", g.assign(value=g.n))  # target (attempts and successes)
pt_s = pt[pt.coup == 2].groupby(["iso3", "year"]).size().rename("value").reset_index()
add("_coup_success", g[["iso3", "year"]].merge(pt_s, how="left").fillna({"value": 0}))

# ---------------------------------------------------------------- Ethnic exclusion (EPR)
print("EPR")
epr = pd.read_csv(RAW / "epr/EPR-2023.csv")
epr["iso3"] = to_iso(epr.statename)
epr["year"] = epr.apply(lambda r: list(range(int(r["from"]), int(r["to"]) + 1)), axis=1)
epr = epr.explode("year")
epr["excl"] = epr.status.isin(["DISCRIMINATED", "POWERLESS"]) * epr["size"]
add("excluded_population", epr.groupby(["iso3", "year"], as_index=False)["excl"].sum().rename(columns={"excl": "value"}))

# ---------------------------------------------------------------- State capacity
print("State capacity")
hs = pd.read_stata(RAW / "hanson_sigman/HansonSigman_source.dta", columns=["iso3", "year", "Capacity"])
add("hanson_sigman_capacity", hs.rename(columns={"Capacity": "value"}))
spi = pd.read_csv(RAW / "wb_spi/SPI_index.csv")
add("statistical_performance", spi.rename(columns={"iso3c": "iso3", "date": "year", "SPI.INDEX": "value"}))
inf = pd.read_csv(RAW / "inform/inform_risk_trends.csv")
for code, ind in [("CC", "inform_lack_coping")]:
    add(ind, inf[inf.IndicatorId == code].rename(columns={"Iso3": "iso3", "GNAYear": "year", "IndicatorScore": "value"}))
# Natural hazard sub-index (0-10) from the INFORM Risk 2025 model workbook
im = pd.read_excel(RAW / "inform/inform_risk_2025_v070.xlsx", sheet_name="INFORM Risk 2025 (a-z)", header=1).iloc[1:]
add("inform_natural_hazard", im.rename(columns={"ISO3": "iso3", "Natural": "value"}).assign(year=2025))


# ---------------------------------------------------------------- IMF DataMapper (WEO incl. forecasts to 2031)
print("IMF")
def datamapper(code: str) -> pd.DataFrame:
    j = json.load(open(RAW / f"imf_datamapper/{code}.json"))["values"][code]
    return pd.DataFrame([(k, int(y), v) for k, ys in j.items() for y, v in ys.items()], columns=["iso3", "year", "value"])

FIRST_FORECAST = 2026  # WEO Oct 2026: 2026 onward are projections
debt = datamapper("GGXWDG_NGDP")
add("gov_debt", debt[debt.year < FIRST_FORECAST])
add("gov_debt", debt[debt.year >= FIRST_FORECAST], kind="proj")
infl = datamapper("PCPIPCH")
infl = infl.sort_values(["iso3", "year"])
infl["value"] = infl.groupby("iso3")["value"].transform(lambda s: s.rolling(5, min_periods=3).median())
add("inflation_5y", infl[infl.year < FIRST_FORECAST])
growth = datamapper("NGDP_RPCH")
add("_gdp_growth", growth[growth.year < FIRST_FORECAST])
gf = growth[(growth.year >= FIRST_FORECAST)].groupby("iso3", as_index=False)["value"].mean().assign(year=2031)
add("imf_growth_forecast", gf, kind="proj")
# Observed analogue for the backtest: trailing 5-year mean real growth
gr = growth[growth.year < FIRST_FORECAST].sort_values(["iso3", "year"])
gr["value"] = gr.groupby("iso3")["value"].transform(lambda s: s.rolling(5, min_periods=3).mean())
add("imf_growth_forecast", gr)

# Pandemic preparedness: Global Health Security Index (2019 and 2021 editions)
ghs = pd.read_csv(RAW / "ghs_index/2021-GHS-Index-April-2022.csv", encoding="utf-8-sig")
ghs["iso3"] = to_iso(ghs.Country)
add("health_security", ghs.rename(columns={"Year": "year", "OVERALL SCORE": "value"}))

# ---------------------------------------------------------------- Food, water
print("Food and water")
z = zipfile.ZipFile(RAW / "faostat/Food_Security_Data_E_All_Data_(Normalized).zip")
fao = pd.read_csv(z.open("Food_Security_Data_E_All_Data_(Normalized).csv"), encoding="latin1",
                  usecols=["Area Code (M49)", "Item", "Year", "Value"])
fao["iso3"] = to_iso(fao["Area Code (M49)"].str.strip("'").str.lstrip("0"), src="UNcode")
fao["year"] = fao.Year.astype(str).str[:4].astype(int) + np.where(fao.Year.astype(str).str.len() > 4, 1, 0)  # 3-yr avg -> mid-year
fao["value"] = pd.to_numeric(fao.Value.astype(str).str.replace("<", "").str.replace(">", ""), errors="coerce")
for item, ind in [("Prevalence of severe food insecurity in the total population (percent) (3-year average)", "severe_food_insecurity"),
                  ("Cereal import dependency ratio (percent) (3-year average)", "cereal_import_dependency")]:
    add(ind, fao[fao.Item == item])

z = zipfile.ZipFile(RAW / "aqueduct/aqueduct-4-0-country-rankings.zip")
f = [n for n in z.namelist() if n.endswith(".xlsx")][0]
aq_b = pd.read_excel(z.open(f), sheet_name="country_baseline")
aq_b = aq_b[(aq_b.indicator_name == "bws") & (aq_b.weight == "Tot")]
add("water_stress", aq_b.rename(columns={"gid_0": "iso3", "score": "value"}).assign(year=2023))
aq_f = pd.read_excel(z.open(f), sheet_name="country_future")
aq_f = aq_f[(aq_f.indicator_name == "bws") & (aq_f.weight == "Tot") & (aq_f.scenario == "bau") & (aq_f.year == 2050)]
add("water_stress", aq_f.rename(columns={"gid_0": "iso3", "score": "value"}), kind="proj")

# ---------------------------------------------------------------- Climate
print("Climate")
z = zipfile.ZipFile(RAW / "nd_gain/nd_gain_country_index_2026_release_data_v2.zip")
for part, ind in [("vulnerability/vulnerability.csv", "ndgain_vulnerability"), ("readiness/readiness.csv", "ndgain_readiness")]:
    d = pd.read_csv(z.open(f"resources 2/{part}"))
    add(ind, wide_years_to_long(d.drop(columns=["Name"]), "ISO3"))
ck = json.load(open(RAW / "wb_cckp/cckp_tas_2040-2059_ssp245.json"))["data"]
ck = pd.DataFrame([(k, list(v.values())[0]) for k, v in ck.items()], columns=["iso3", "value"]).assign(year=2050)
add("heat_2050", ck, kind="proj")

# ---------------------------------------------------------------- Demography (UN WPP 2024, medium variant)
print("WPP")
wpp = pd.read_csv(RAW / "un_wpp/WPP2024_Demographic_Indicators_Medium.csv.gz",
                  usecols=["ISO3_code", "Time", "TPopulation1July", "LEx", "CNMR", "TFR"], low_memory=False)
wpp = wpp.dropna(subset=["ISO3_code"]).rename(columns={"ISO3_code": "iso3", "Time": "year"})
wpp["iso3"] = wpp.iso3.replace({"XKX": "XKX"})
obs, prj = wpp[wpp.year <= 2024], wpp[wpp.year > 2024]
add("life_expectancy", obs.rename(columns={"LEx": "value"}))
add("life_expectancy", prj[prj.year == 2050].rename(columns={"LEx": "value"}), kind="proj")
nm = obs.sort_values(["iso3", "year"]).copy()
nm["value"] = nm.groupby("iso3")["CNMR"].transform(lambda s: s.rolling(10, min_periods=5).mean())
add("net_migration", nm)
# Population change over the next 25 years (%/yr): projection only; backtest uses trailing 10-yr growth
p = wpp.pivot_table(index="iso3", columns="year", values="TPopulation1July")
add("pop_change", pd.DataFrame({"iso3": p.index.values, "year": 2050, "value": (((p[2050] / p[2025]) ** (1 / 25) - 1) * 100).values}), kind="proj")
po = obs.sort_values(["iso3", "year"]).copy()
po["value"] = po.groupby("iso3")["TPopulation1July"].transform(lambda s: ((s / s.shift(10)) ** 0.1 - 1) * 100)
add("pop_change", po)

age = pd.read_csv(RAW / "un_wpp/WPP2024_PopulationByAge5GroupSex_Medium.csv.gz",
                  usecols=["ISO3_code", "Time", "AgeGrpStart", "PopTotal"], low_memory=False)
age = age.dropna(subset=["ISO3_code"]).rename(columns={"ISO3_code": "iso3", "Time": "year"})
a = age.assign(grp=pd.cut(age.AgeGrpStart, [-1, 14, 24, 64, 200], labels=["child", "youth", "adult", "old"]))
a = a.pivot_table(index=["iso3", "year"], columns="grp", values="PopTotal", aggfunc="sum", observed=False).reset_index()
a["oadr"] = a.old / (a.youth + a.adult) * 100
a["youth_bulge"] = a.youth / (a.youth + a.adult) * 100
add("old_age_dependency", a[a.year <= 2024].rename(columns={"oadr": "value"}))
add("old_age_dependency", a[a.year == 2050].rename(columns={"oadr": "value"}), kind="proj")
add("youth_bulge", a[a.year <= 2024].rename(columns={"youth_bulge": "value"}))
add("youth_bulge", a[a.year == 2035].rename(columns={"youth_bulge": "value"}), kind="proj")

# ---------------------------------------------------------------- Health
print("Health")
ig = pd.read_csv(RAW / "un_igme/unigme.csv", usecols=["REF_AREA", "INDICATOR", "SEX", "WEALTH_QUINTILE", "TIME_PERIOD", "OBS_VALUE", "DATA_SOURCE"])
ig = ig[(ig.INDICATOR == "CME_MRY0T4") & (ig.SEX == "_T") & (ig.WEALTH_QUINTILE == "_T") & (ig.DATA_SOURCE == "UN_IGME")]
ig = ig.assign(year=ig.TIME_PERIOD.astype(str).str[:4])
add("under5_mortality", ig.rename(columns={"REF_AREA": "iso3", "OBS_VALUE": "value"}))


def gho(code: str) -> pd.DataFrame:
    v = pd.DataFrame(json.load(open(RAW / f"who_gho/{code}.json"))["value"])
    v = v[v.SpatialDimType == "COUNTRY"]
    if "Dim1" in v and v.Dim1.notna().any():
        v = v[v.Dim1.isin(["SEX_BTSX", "BTSX"]) | v.Dim1.isna()]
    return v.rename(columns={"SpatialDim": "iso3", "TimeDim": "year", "NumericValue": "value"})

add("healthy_life_expectancy", gho("WHOSIS_000002"))
add("uhc_coverage", gho("UHC_INDEX_REPORTED"))

# ---------------------------------------------------------------- Knowledge
print("Knowledge")
z = zipfile.ZipFile(RAW / "wb_hci/HCI_CSV.zip")
hci = pd.read_csv(z.open("HCIData.csv"))
for code, ind in [("HD.HCI.HLOS", "learning_outcomes"), ("HD.HCI.OVRL", "human_capital_index")]:
    d = hci[hci["Indicator Code"] == code].drop(columns=["Country Name", "Indicator Name", "Indicator Code"])
    add(ind, wide_years_to_long(d, "Country Code"))
hdr = pd.read_csv(RAW / "undp_hdr/HDR26_Composite_indices_complete_time_series.csv", encoding="latin1")


def hdr_series(prefix: str) -> pd.DataFrame:
    cols = [c for c in hdr.columns if c.startswith(prefix + "_") and c[len(prefix) + 1:].isdigit()]
    d = hdr[["iso3"] + cols].melt(id_vars="iso3", var_name="year", value_name="value")
    d["year"] = d.year.str[len(prefix) + 1:]
    return d

add("mean_years_schooling", hdr_series("mys"))
add("gender_inequality", hdr_series("gii"))
add("_hdi", hdr_series("hdi"))  # benchmark
import pyreadr  # noqa: E402

wc = list(pyreadr.read_r(RAW / "wittgenstein/mys.rds").values())[0]
wc = wc[(wc.sex == "Both") & wc.age.isin(["25--29", "30--34", "35--39", "40--44", "45--49", "50--54", "55--59", "60--64"])]
wc = wc.groupby(["country_code", "year"], as_index=False)["mys"].mean()
wc["iso3"] = to_iso(wc.country_code.astype(int).astype(str), src="UNcode")
add("mean_years_schooling", wc[wc.year == 2050].rename(columns={"mys": "value"}), kind="proj")

# ---------------------------------------------------------------- Prosperity
print("Prosperity")
eci = pd.read_csv(RAW / "atlas_eci/growth_proj_eci_rankings.csv")
add("economic_complexity", eci.rename(columns={"country_iso3_code": "iso3", "eci_hs92": "value"}))
gp = eci.dropna(subset=["growth_proj"])
add("atlas_growth_projection", gp.rename(columns={"country_iso3_code": "iso3", "growth_proj": "value"}))  # made in each year: usable as-of
cip = json.load(open(RAW / "unido_cip/cip_by_year.json"))
cip = pd.DataFrame([(y, r["cc"], r["v"]) for y, b in cip.items() for r in b["data"] if r["vc"] == "cip"], columns=["year", "m49", "value"])
cip["iso3"] = to_iso(cip.m49.str.lstrip("0"), src="UNcode")
add("industrial_competitiveness", cip)

# ---------------------------------------------------------------- Freedom and rule of law
print("Freedom")
wjp = []
for p in sorted((RAW / "wjp").glob("wjp_roli_*.csv")):
    import csv
    recs = list(csv.reader(open(p, encoding="utf-8", errors="replace")))
    width = max(len(r) for r in recs)
    d = pd.DataFrame([r + [""] * (width - len(r)) for r in recs]).set_index(0).T
    code_col = [c for c in d.columns if str(c).strip().lower() == "country code"][0]
    score_col = [c for c in d.columns if "overall score" in str(c).lower()]
    if not score_col:
        continue
    yr = int(p.stem.split("_")[-1][:4])
    wjp.append(pd.DataFrame({"iso3": d[code_col], "year": yr, "value": d[score_col[0]]}))
add("wjp_rule_of_law", pd.concat(wjp))
efw = pd.read_excel(RAW / "fraser_efw/EFW_2026_For_Researchers.xlsx", sheet_name="EFW Panel Dataset")
add("economic_freedom", efw.rename(columns={"ISO_Code": "iso3", "Year": "year", "ECONOMIC FREEDOM ALL AREAS Panel Data Set": "value"}))

# ---------------------------------------------------------------- Wellbeing and fairness
print("Wellbeing")
whr = pd.read_excel(RAW / "gallup_whr/WHR26_Data_Figure_2.1.xlsx")
whr["iso3"] = to_iso(whr["Country name"])
add("life_evaluation", whr.rename(columns={"Year": "year", "Life evaluation (3-year average)": "value"}))
z = zipfile.ZipFile(RAW / "swiid/swiid9_92.zip")
sw = pd.read_csv(z.open("swiid9_92/swiid9_92_summary.csv"))
sw["iso3"] = to_iso(sw.country)
add("income_inequality", sw.rename(columns={"gini_disp": "value"}))
wbl = pd.read_excel(RAW / "wbl/WBL2024-1-0-Historical-Panel-Data.xlsx", sheet_name="WBL Panel 2024", header=None)
hdr_row = wbl.index[wbl.apply(lambda r: r.astype(str).str.contains("ISO Code", case=False).any(), axis=1)][0]
wbl.columns = wbl.iloc[hdr_row]
wbl = wbl.iloc[hdr_row + 1:]
code = [c for c in wbl.columns if "iso" in str(c).lower()][0]
yr = [c for c in wbl.columns if "report year" in str(c).lower() or str(c).strip().lower() == "year"][0]
idx = [c for c in wbl.columns if str(c).strip().upper().startswith("WBL INDEX")][0]
add("women_legal_rights", wbl.rename(columns={code: "iso3", yr: "year", idx: "value"}))

# ---------------------------------------------------------------- Innovation and connectivity
print("Innovation")
gii = pd.read_excel(RAW / "wipo_gii/gii_data.xlsx", sheet_name="Data")
gii = gii[gii.NAME == "Global Innovation Index"].assign(year=2025)
add("innovation_index", gii.rename(columns={"ISO3": "iso3", "SCORE": "value"}))
itu = []
for sheet, yr in [("IDI 2026 Data", 2024), ("IDI 2025 Data", 2023), ("IDI 2024 Data", 2022)]:
    d = pd.read_excel(RAW / "itu/itu_idi_2026.xlsx", sheet_name=sheet, header=None)
    hr = d.index[d.iloc[:, 0].astype(str).str.strip().str.lower() == "iso3"][0]
    d.columns = [str(c).strip() for c in d.iloc[hr]]
    d = d.iloc[hr + 1:]
    sc = [c for c in d.columns if c.lower().startswith("idi") or "ict development index" in c.lower()]
    itu.append(pd.DataFrame({"iso3": d.iloc[:, 0], "year": yr, "value": d[sc[0]]}))
add("ict_development", pd.concat(itu))
oa = json.load(open(RAW / "openalex/openalex_works_by_country_year.json"))
oa = pd.DataFrame([(int(y), r["key"].rsplit("/", 1)[-1], r["count"]) for y, lst in oa.items() for r in lst], columns=["year", "iso2", "n"])
oa["iso3"] = to_iso(oa.iso2, src="ISO2")
oa = oa.merge(POP, how="left")
add("papers_per_capita", oa.assign(value=oa.n / oa["pop"] * 1e6).dropna())

# ---------------------------------------------------------------- Environment
print("Environment")
epi = pd.read_excel(RAW / "yale_epi/epi2026results2026-07-07.xlsx", sheet_name="data")
add("environmental_performance", epi.rename(columns={"iso": "iso3", "EPI.new": "value"}).assign(year=2026))
ow = pd.read_csv(RAW / "owid_core/owid-energy-data.csv", usecols=["iso_code", "year", "low_carbon_share_elec", "per_capita_electricity"])
add("low_carbon_electricity", ow.rename(columns={"iso_code": "iso3", "low_carbon_share_elec": "value"}))
add("electricity_per_capita", ow.rename(columns={"iso_code": "iso3", "per_capita_electricity": "value"}))

# ---------------------------------------------------------------- AI exposure and readiness
print("AI")
# ILO generative-AI exposure (Gmyrek et al. 2025, WP 140): share of each ISCO-08 major group's
# 4-digit occupations in the two highest exposure gradients (3 and 4), applied to each country's
# employment mix by major group (ILOSTAT EMP_TEMP_SEX_OCU_NB_A, latest year since 2015).
ilo = pd.read_excel(RAW / "ilo_genai_exposure/Final_Scores_ISCO08_Gmyrek_et_al_2025.xlsx",
                    usecols=["ISCO_08", "potential25"]).drop_duplicates("ISCO_08")
ilo["g"] = "g" + ilo.ISCO_08.astype(str).str.zfill(4).str[0]
ilo["high"] = ilo.potential25.str.contains("Gradient 3|Gradient 4")
high = ilo.groupby("g")["high"].mean().reindex([f"g{i}" for i in range(10)]).fillna(0.0)  # g0 armed forces: not scored, 0
_occ_csv = RAW / "ilostat/occupation_shares_latest.csv"
if _occ_csv.exists():  # the published scores use this snapshot (made on the Mac, Dec 2026)
    occ = pd.read_csv(_occ_csv)
else:  # rebuild from the raw ILOSTAT file: latest year since 2015 with ISCO-08 groups 1-9 (a newer
    # download picks later years for some countries, so scores can differ from the published ones)
    print("  occupation_shares_latest.csv missing: rebuilding from EMP_TEMP_SEX_OCU_NB_A")
    _o = pd.read_csv(RAW / "ilostat/EMP_TEMP_SEX_OCU_NB_A.csv.gz")
    _o = _o[(_o.sex == "SEX_T") & _o.classif1.str.match(r"OCU_ISCO08_\d$") & (_o.time >= 2015)]
    _o = _o.assign(g="g" + _o.classif1.str[-1]).pivot_table(index=["ref_area", "time"], columns="g", values="obs_value", aggfunc="sum")
    _o = _o.dropna(subset=[f"g{i}" for i in range(1, 10)]).fillna(0).reset_index()
    occ = _o.sort_values("time").groupby("ref_area").tail(1).rename(columns={"ref_area": "iso3", "time": "year"})
occ["iso3"] = occ.iso3.replace({"KOS": "XKX"})
g = occ[[f"g{i}" for i in range(10)]]
occ["value"] = (g * high.values).sum(axis=1) / g.sum(axis=1) * 100  # shares over reported groups
add("genai_high_exposure_jobs", occ)
# IMF AI Preparedness Index 2023 (Cazzaniga et al. 2024): sub-indices, each 0-0.25
_aipi_csv = RAW / "imf_aipi/aipi_2023.csv"
if _aipi_csv.exists():
    aipi = pd.read_csv(_aipi_csv).assign(year=2023)
else:  # rebuild from the DataMapper JSON files
    aipi = pd.DataFrame({c: pd.Series({k: v.get("2023") for k, v in json.load(open(RAW / f"imf_aipi/{c}.json"))["values"][c].items()})
                         for c in ["HCLMP", "DI", "IEI", "RE"]}).rename_axis("iso3").reset_index().assign(year=2023)
for code, ind in [("HCLMP", "aipi_labour_cushions"), ("DI", "aipi_digital_infrastructure"),
                  ("IEI", "aipi_innovation"), ("RE", "aipi_regulation")]:
    add(ind, aipi.rename(columns={code: "value"}))

# ---------------------------------------------------------------- Backtest targets / benchmarks only
print("Targets")
rr = pd.read_excel(RAW / "reinhart_rogoff/20160923_global_crisis_data.xlsx")
rr = rr.rename(columns=lambda c: str(c).strip())
crisis = rr[["CC3", "Year"]].copy()
cols = [c for c in rr.columns if c in ("Banking Crisis", "Systemic Crisis", "Domestic_Debt_In_Default", "SOVEREIGN EXTERNAL DEBT 1: DEFAULT and RESTRUCTURINGS, 1800-2012--Does not include defaults on WWI debt to United States and United Kingdom and post-1975 defaults on Official External Creditors", "Currency Crises")]
crisis["value"] = rr[cols].apply(pd.to_numeric, errors="coerce").fillna(0).gt(0).any(axis=1).astype(int)
add("_financial_crisis", crisis.rename(columns={"CC3": "iso3", "Year": "year"}))
fsi = pd.read_excel(RAW / "fsi/FSI-2023-DOWNLOAD.xlsx")
fsi["iso3"] = to_iso(fsi.Country)
add("_fsi", fsi.rename(columns={"Total": "value"}).assign(year=2023))
add("_inform_risk", inf[inf.IndicatorId == "INFORM"].rename(columns={"Iso3": "iso3", "GNAYear": "year", "IndicatorScore": "value"}))

OUT.mkdir(parents=True, exist_ok=True)
long = pd.concat(rows, ignore_index=True)[["iso3", "indicator", "year", "value", "kind"]]
long.to_parquet(OUT / "indicators_long.parquet", index=False)
print(f"wrote {len(long):,} rows, {long.indicator.nunique()} indicators -> {OUT / 'indicators_long.parquet'}")
