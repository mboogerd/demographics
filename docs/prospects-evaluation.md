# Future prospects index: independent evaluation

_December 2026. A critical review of the index described in [prospects-method.md](prospects-method.md), written from the reviewer's side rather than the builder's. All numbers come from [`index/evaluate.py`](../index/evaluate.py), which rebuilds the backtest and adds the checks below (output: `data/derived/prospects/evaluation.json`). The review covers the 14-pillar version; the AI pillars (S8, F8) added on 12 December are not backtestable and are discussed separately in section 6._

## Summary

The index is carefully built and its headline backtest holds up: rebuilding it from the raw data gives the same numbers (S AUC 0.779, leave-one-origin-out 0.833 with income and past events), and the obvious leakage routes barely move it. That said, five findings matter more than the headline:

1. **Survivability is mostly a development score.** Flourishing predicts catastrophic setbacks as well as Survivability does (AUC 0.774 against 0.779; the difference has a 95% interval of −0.02 to +0.03). Two single F pillars (F4 freedom and rule of law, F5 wellbeing) score 0.77 by themselves. S and F correlate at ρ = 0.89 across countries today. S does not yet measure something distinct from "how developed is this country".
2. **The composite barely beats one input.** WGI political stability alone has AUC 0.759; the 30-indicator S adds 0.02, with an interval that includes zero (−0.02 to +0.05).
3. **The "to 2050" part changes almost nothing.** Ranking on current levels only gives ρ = 0.999 with the published FP ranks (median shift 1 place). The projection is a label more than a forecast, and the backtest only checks 10 years.
4. **A few single indicators drive famous outliers.** Israel falls from about 38th to 174th on S because of one UCDP attribution choice; the United States ranks 61st on S, below Uzbekistan, Azerbaijan and Belarus, because public debt counts as heavily as war risk under the soft minimum.
5. **The rank bands understate uncertainty.** They only vary weights and imputation, so Denmark shows a band of 1–1. Measurement error in the sources and forecast error are not in them.

None of this makes the index wrong. It means the claims should be narrowed (S is a strong general fragility ranking, not a set of distinct survival risks to 2050), and the recommendations at the end show how to make S and F separate and the projection meaningful.

## Update, 12 December (evening): missing dimensions added

Most of the dimensions in section 5 are now in the index. See "Dimensions added after the review" in [prospects-method.md](prospects-method.md#validation) for details.

| Dimension from section 5 | Now covered by | Pillar |
|---|---|---|
| External threat and alliances | S9 external security (allies, rivals, balance), built separately | S9 |
| Leader and succession risk | Personalist rule (V-Dem `v2x_neopat`). Leader age and tenure have no current data (Archigos ends 2015, REIGN 2021) | S2 |
| Repression and mass-atrocity risk | Freedom from political killings and torture (V-Dem `v2x_clphy`). The Early Warning Project is not yet downloaded | S2 |
| Social unrest | Mass mobilisation (V-Dem `v2cagenmob`), since ACLED needs an API key | S2 |
| Financial-cycle risk | 5-year rise in private credit to GDP (WDI). The current account was tried and dropped because it showed no signal | S4 |
| Export concentration | Fuels, ores and metals share of merchandise exports (WDI) | S4 |
| Pandemic preparedness | Global Health Security Index 2021 | S3 |
| Coastal exposure | Population below 5 m elevation (WDI, 2015 estimate) | S6 |
| Crime and lethal violence | Homicide rate (WDI/UNODC), as personal safety | F5 |
| Poverty and labour market | Extreme poverty at $3.00/day (PIP via WDI) and unemployment (ILO via WDI) | F5, F3 |
| Social cohesion and trust | **Still missing.** WVS/EVS need registration | |

**Effect on the backtest:** S AUC rose from 0.768 to 0.777, onsets from 0.696 to 0.716, and leave-one-origin-out with income and past events from 0.821 to 0.826. Each indicator was also checked against the event it is meant to anticipate:
- Repression predicts conflict (AUC 0.80 alone).
- Mass mobilisation is the index's best single predictor of autocratisation onsets (0.65).
- Credit booms predict banking crises (0.62).

At the level of S, banking crises (0.32) and autocratisation (0.54) are still poorly predicted, because averaging inside a pillar dilutes them. A separate financial-crisis flag would be the next step.

**Effect on the findings above:**
- China's S2 falls from 91 to 66 now that personalism and repression count. This addresses the "rewards consolidated autocracy" point.
- The United States' S4 rises from 29 to 53 because it has no credit boom and little commodity dependence, and its S rank improves to 45.
- The Survivability–Flourishing correlation falls only a little, from 0.89 to 0.82 (the AI and alliance pillars contribute too). The structural findings in sections 1 to 4 stand, and the priority-1 fixes (Israel S1, reserve-currency debt, heat band, wider bands) are still open.

## 1. Is the backtest valid?

### What holds up

| Check | Result | Verdict |
|---|---|---|
| Reproduce published numbers from raw data | AUC 0.779, LOO 0.833 (published 0.78 / 0.84) | Reproduces |
| Goalposts computed only from data up to each origin (instead of 2000–2026) | AUC 0.775 | Negligible leakage |
| Drop V-Dem ERT "ongoing autocratisation" (episodes are dated with hindsight) | AUC 0.776; autocratisation AUC unchanged at 0.59 | Negligible leakage |
| Country-cluster bootstrap (500 draws) | 95% interval 0.72–0.83 | Signal is real |
| Onsets only (no setback in the previous 10 years, n = 361, 17% have one) | AUC 0.74 (interval 0.66–0.81) | Not just persistence |
| 20-year window from 2000 and 2005 | AUC 0.78 (conflict 0.79) | Signal persists at 20 years |
| Against the Fragile States Index as of 2010 and 2015 | S 0.73 / 0.80, FSI 0.72 / 0.79; onsets S 0.75 / 0.69, FSI 0.71 / 0.62 | S matches or beats FSI |

The onset result is the most reassuring: S is not simply re-detecting countries already at war.

### What is weaker than it looks

- **Discrimination is mostly between income groups.** Within the poorest third of country-origins S has AUC 0.67, within the middle third 0.66, and within the richest third 0.90 (where events are rare). Among poor countries, where most setbacks happen, S separates the next Sudan from the next Senegal only modestly.
- **The target is dominated by income collapses.** "GDP per capita 20% below its previous peak" fires for 25% of country-origins, and in 110 of 298 positive cases it is the only event. 20 of 180 such collapses are only the 2020–21 pandemic dip (tourism islands). Conflict (14%), coups (6%) and high inflation (5%) are the rarer, more catastrophic events, yet carry less weight in the AUC.
- **The leave-one-origin-out validation is not forward-only.** When testing on origin 2005, the model trains on 2010 and 2015, whose inputs overlap 2005's outcome window. With only 2–3 parameters the effect is small, but a forward-chaining split (train on origins whose outcome window has closed) is the honest version.
- **Revised data cannot be tested with this setup.** WGI, WDI GDP (ICP rebasing), WPP life expectancy and FAO undernourishment are all re-estimated backwards with later information. The probes above cover goalposts and ERT, not revisions. True real-time vintages exist for the IMF WEO (historical forecast database back to 1990) and for WGI releases; these would let the macro and governance parts be tested as they were known at the time.
- **The backtest checks a reduced index.** Only 42 of 61 indicators exist by 2000 and 51 by 2015; GII, ITU IDI, EPI, Aqueduct, WJP, INFORM, SPI, HCI and ViEWS are never tested. The nudged weights are therefore fitted on a different index than the one published.
- **The nudged weights are fitted on a small, overlapping sample.** The raw fit sets S4 (macro) and S7 (demography) close to zero; blending 50/50 with equal weights and flooring S5–S7 at 1 is a reasonable guard, but the final weights are mostly theory. That is fine as long as the method doc says so.
- **Flourishing is validated against itself.** The target composite (life expectancy, GDP, schooling, liberal democracy) is built from inputs that are also in F, so ρ = 0.93 is close to tautological. The useful number is the partial ρ of 0.11 with the 10-year change, which is small. A target that is not an input (change in WHR life evaluation, emigration, or the HDI-adjusted change) would be a fairer test.
- **No calibration.** S is a 0–100 score with no stated meaning. A logistic fit of the backtest gives a Brier score of 0.166 (gdp + past events + S), which could turn S into "probability of a setback within 10 years", a far more useful number for readers.

### Banking crises and autocratisation

The method doc is right to report these separately. The banking-crisis AUC of 0.34 is the expected sign: financial depth creates crisis exposure, and the index has no credit-cycle indicator. The Reinhart–Rogoff target also ends in 2016 and covers 70 countries; Laeven–Valencia (updated to 2017, and later extensions) is the standard alternative. Autocratisation (0.59) is weakly predicted because the index rewards consolidated regimes in S2 (see 3).

## 2. Comparison with external benchmarks

| Pair | Spearman ρ (183 countries) |
|---|---|
| S vs Fragile States Index 2023 (inverted) | 0.85 |
| S vs INFORM Risk 2025 (inverted) | 0.80 |
| F vs HDI 2025 | 0.94 |
| F vs Legatum Prosperity Index | 0.95 |
| F vs SDG Index | 0.94 |
| FP vs HDI | 0.91 |
| S vs F | 0.89 |

F is close to a re-weighted HDI/Legatum. That is not a flaw for a wellbeing index, but it means F adds little that a reader could not get from the HDI, except the projection, which in practice changes little (see 4).

### Largest disagreements with FSI (S rank vs FSI rank, of 183)

**S much more optimistic than FSI:** Azerbaijan (45 vs 103), Bosnia (44 vs 102), Rwanda (78 vs 135), Türkiye (72 vs 127), Kyrgyzstan (56 vs 110), Eswatini, Georgia, Belarus (48 vs 95), Serbia, Uzbekistan (42 vs 85), Tajikistan. Most are consolidated autocracies or hybrid regimes: S2's "regime consolidation" term and the absence of repression, succession and elite-split indicators make them look stable.

**S much more pessimistic than FSI:** Israel (174 vs 37), Turkmenistan (153 vs 76), Oman (116 vs 43), Vietnam (126 vs 62), Suriname, Gabon, Cuba, Panama (103 vs 43), UAE (73 vs 24), Namibia, Mauritius (69 vs 26). These are driven by S6 (heat band and ND-GAIN), S5 (fossil rents, water stress) and S4 (debt), which FSI ignores. Some are defensible long-run risks (Gulf heat and fossil-transition exposure); Panama, Mauritius and Vietnam at the level of Gabon are hard to defend.

### Largest disagreements with HDI (F rank vs HDI rank)

**F above HDI:** Estonia (10 vs 34), Brazil, Vietnam, Senegal, Kenya, El Salvador, Nepal, Barbados. Freedom, fairness and environment pillars lift them.
**F below HDI:** Bahrain (98 vs 32), Iran (139 vs 75), Saudi Arabia (88 vs 27), Kuwait (109 vs 51), Qatar (78 vs 35), UAE (41 vs 11), Turkmenistan, Algeria, Iraq. The geometric mean penalises low freedom and environment scores; this is a deliberate value choice and should be stated as such on the site.

### Face-validity spot checks (S rank / F rank / FP rank)

| Country | S | F | FP | What drives it |
|---|---|---|---|---|
| United States | 61 | 24 | 38 | S4 macro 29 (debt, interest) pulls S down under p = −2; reserve-currency status is exempted for reserves but not for debt |
| Japan | 49 | 19 | 27 | Same mechanism, S4 32 |
| China | 50 | 50 | 49 | S2 91 (consolidated regime) |
| Israel | 174 | 31 | 136 | S1 = 0: Gaza war deaths counted under Israel by UCDP location coding |
| Ukraine | 176 | 63 | 145 | S1 = 0 (defensible) |
| Qatar / UAE | 63 / 73 | 78 / 41 | 67 / 52 | S2 ≈ 96–99; S6 low (heat) |
| India | 141 | 119 | 130 | S6 27 (heat band, climate vulnerability) |
| Bangladesh | 161 | 150 | 160 | S6 16 |
| Venezuela | 167 | 136 | 156 | S3 15, S4 21 (defensible) |

Two mechanisms recur: **(a)** one pillar near the floor dominates S (by design), so any measurement error in that pillar becomes a rank error of 50–130 places; dropping S1 moves Israel 136 places, dropping S3 moves Turkmenistan 92. **(b)** S6 heat is "country mean temperature above 13 °C", which mostly encodes latitude; the tropics and the Gulf are penalised regardless of humidity, adaptation or population distribution.

## 3. Sensitivity

| Variation (from the published version) | Rank ρ | Median shift | Biggest mover |
|---|---|---|---|
| S with equal weights (not nudged) | 0.992 | 3 | United States (31 places) |
| S with p = 0 (geometric) | 0.988 | 4 | Turkmenistan |
| S with p = 1 (arithmetic) | 0.965 | 7 | Turkmenistan (66) |
| S with p = −10 (near minimum) | 0.976 | 6 | United States (59) |
| FP from current levels only | 0.999 | 1 | Suriname (9) |
| FP from projections only | 0.998 | 2 | Samoa (11) |
| Drop S6 | 0.949 | 7 | Vietnam (71) |
| Drop S3 | 0.967 | 6 | Turkmenistan (92) |
| Drop S1 | 0.965 | 3 | Israel (136) |
| Drop any F pillar | ≥ 0.985 | 2–5 | Bahrain (41, F7) |

Conclusions: the overall ordering is robust, but individual countries are not, and the United States is the single most weight-sensitive country. The F pillars are redundant with each other (mean pillar correlation 0.72; S pillars 0.27); the first principal component of all 14 pillars explains 57% of their variance. S3 state capacity and S6 climate correlate 0.77–0.88 with the F pillars, which is the main reason S and F move together.

**Shared inputs.** WGI appears in S2, S3 and F4, and V-Dem in S2 and F4. ND-GAIN readiness (S6) is itself built from governance and education data. Part of the S–F correlation is the same source counted twice.

**Imputation and staleness.** S4 (19% imputed), F6 (19%), F5 (15%), F3 (13%) and S5 (13%) lean on imputation. All current values of fossil rents (2021), harmonised learning outcomes and the Human Capital Index (2020) are older than 2022.

## 4. Is the 2050 horizon real?

The level/projection blend is 0.6/0.4, but most projections are either official ones for slow variables (WPP, Wittgenstein) or damped 10-year trends. Both move slowly relative to the cross-country spread, which is why level-only and projection-only ranks agree at ρ ≈ 0.999. In effect the index ranks today's structural position and labels it 2050. That is a respectable thing to do (persistence is the best forecaster of levels), but the site should say so, or the projection should be made to bite:

- Use scenario projections that genuinely diverge: SSP GDP per capita and population to 2100 (IIASA SSP database v3, 2024), IHME population and health forecasts, IMF WEO medium-term debt paths, CCKP hot-days indicators under SSP2-4.5 and SSP3-7.0.
- Model mean reversion explicitly: fast-growing poor countries converge, rich laggards stagnate. A conditional-convergence regression on the 1990–2025 panel would give a defensible F3 projection.
- Validate the projection directly: as of 2000, did the projected 2025 pillar scores beat the 2000 levels at predicting 2025 values? This is cheap to add to the backtest.

## 5. Missing dimensions and better data

### Dimensions the index does not cover

| Missing dimension | Why it matters for 2050 | Data (status in this repo) |
|---|---|---|
| **External threat and alliances** | Ukraine shows a country's own indicators cannot see an invasion. Exposure to a hostile great power, territorial disputes and alliance cover are the missing signal | ATOP alliances (have), COW capabilities/CINC (have), UN voting ideal-point distance to neighbours (have), Thompson strategic rivalries, ICOW territorial claims, SIPRI milex (have) |
| **Leader and succession risk** | Consolidated autocracies score high on S2, yet personalist regimes face succession crises; leader age and tenure are strong coup and instability predictors | Archigos (have, to 2015), REIGN (have, dormant), V-Dem neopatrimonialism `v2x_neopat` and personalism, Geddes–Wright–Frantz regime types |
| **Repression and mass atrocity risk** | Autocratisation AUC is weak; repression predicts later breakdown | Early Warning Project statistical risk assessment (free, annual, 160+ countries), V-Dem physical violence index `v2x_clphy` |
| **Social unrest** | Protest waves precede coups and regime change | Mass Mobilization (have, ends 2020), ACLED (needs key), NAVCO (have) |
| **Financial-cycle risk** | Explains the 0.34 banking-crisis AUC | Private credit growth over 5 years (WDI `FS.AST.PRVT.GD.ZS`, free, global), BIS credit gap (44 countries, have), current-account balance (IMF DataMapper `BCA_NGDPD`, have but unused), FX share of debt (IDS, have) |
| **Export and fiscal concentration** | Commodity-dependent states collapse when prices fall (Venezuela, Angola) | Export concentration from BACI or Atlas (have Atlas), commodity share of fiscal revenue (IMF WoRLD 2026 update) |
| **Pandemic and health-system preparedness** | A 2050 survivability index should see the next pandemic | Global Health Security Index (have, unused) |
| **Coastal and sea-level exposure** | Bangladesh, Netherlands, small islands | Population in low-elevation coastal zones (WDI `EN.POP.EL5M.ZS`), CIESIN LECZ |
| **Crime and lethal violence** | Latin America's main security risk is homicide, not war; S1 sees none of it | UNODC homicide rate (in WDI `VC.IHR.PSRC.P5`) |
| **Social cohesion and trust** | Cohesion predicts recovery from shocks | WVS/EVS (needs registration), Gallup via WHR (have), EPR (have) |
| **Poverty and labour market (F)** | F has no poverty, unemployment or informality measure | World Bank PIP (failed download; retry), ILOSTAT (have) |

The AI exposure and readiness pillars, being added in a separate thread, are commented on in section 6.

### Better or additional data for existing pillars

| Pillar | Weakness | Better data |
|---|---|---|
| S1 | UCDP location coding puts Gaza under Israel; no external-threat signal | Attribute by actor (UCDP dyadic data) or use GED events inside the country's own recognised territory; add GPI "external conflicts fought"; neighbour conflict from GED within 100 km of borders |
| S2 | Rewards consolidated autocracy; no leader, succession or repression signal | Add the items in the table above; consider replacing "regime consolidation" with distance from the anocracy band *and* a personalism penalty |
| S3 | Hanson–Sigman dropped (ends 2015) | V-Dem state-capacity items (`v2stfisccap`, `v2svstterr`, `v2clrspct`), which run to 2025; IMF WoRLD for tax revenue (licence permits use, unlike UNU-WIDER) |
| S4 | Penalises reserve-currency issuers for debt; misses currency and banking risk | Exempt or discount debt for the reserve-currency list as already done for reserves; add current-account, FX debt share, short-term external debt / reserves, credit growth; IMF/WB LIC-DSF debt distress ratings (browser download) |
| S5 | Fossil rents stale (2021); single-year water-stress observation | Fossil rents recomputed from Energy Institute production × prices, or IMF commodity export shares; AQUASTAT dependency ratio for transboundary water (have); FAOSTAT food-price inflation |
| S6 | "Mean temperature above 13 °C" encodes latitude; ND-GAIN readiness duplicates governance | CCKP hot days above 35 °C or wet-bulb indicators, population-weighted; replace ND-GAIN readiness with ND-GAIN vulnerability only (readiness is already in S3/F4); add coastal exposure |
| S7 | Lowest backtest weight; fine as structural | Add labour-force shrinkage 2025–50 and pension spending; consider IHME's alternative fertility forecasts as a scenario |
| F1 | Good | Add NCD mortality 30–70 (WHO, have but unused) |
| F2 | Learning outcomes and HCI end in 2020 | World Bank Human Capital Index Plus (released February 2026); PISA 2022, TIMSS 2023 and PIRLS 2021 country means |
| F3 | Projection is a damped trend | SSP v3 GDP per capita paths; Penn World Table TFP; investment rate |
| F4 | WGI rule of law and corruption overlap S2/S3 | Prefer V-Dem and WJP here and keep WGI in S only, or the reverse, so the same source does not count in both scores |
| F5 | No poverty measure | PIP poverty at $3.00/day and median income |
| F6 | GII and ITU IDI exist only for recent years | Fine for scoring; back-fill with patents (WDI) and OpenAlex for the backtest |
| F7 | EPI only 2026 | Fine |

## 6. Comment on the AI pillars (S8, F8)

The new pillars are sensible in concept and are rightly kept out of the backtest. Three cautions from this review apply to them:

- **F8 overlaps F6.** The IMF AI Preparedness Index innovation and digital infrastructure components are close cousins of GII and ITU IDI; with F pillars already correlating at 0.72, F8 risks counting innovation twice. Check the F6–F8 correlation, and consider merging them.
- **S8 runs against the development gradient**, since GenAI exposure is highest in rich, service-heavy economies. That is useful because it is one of the few S inputs not correlated with F, but it is also untestable for years. Its weight of 1 under a soft minimum could move rich countries noticeably, so report its effect on ranks explicitly.
- The "labour-market cushions" component of AIPI is built from governance and social-protection data already in S3 and F5.

## 7. Prioritised recommendations

**Priority 1: fix claims and outliers (days)**

1. **State what S is:** a general fragility ranking validated at 10–20 years (AUC 0.78, onset 0.74), equal to FSI, not a set of independent survival risks to 2050. Say that the 2050 projection changes ranks only marginally.
2. **Fix the Israel S1 artefact** by attributing UCDP deaths to the territory where they occur under the country's recognised borders, or by actor; until then, flag it on the country panel.
3. **Exempt or discount public debt for reserve-currency issuers** in S4, as is already done for reserves. The United States' S rank of 61 is the most visible face-validity problem.
4. **Replace the heat band** with population-weighted hot days or wet-bulb exposure from CCKP, and drop ND-GAIN readiness from S6 (it duplicates S3 and F4).
5. **Widen the rank bands** with source measurement error (WGI and V-Dem publish standard errors) and an empirical forecast-error term from the backtest.

**Priority 2: make S distinct from F (weeks)**

6. **Stop sharing sources across S and F** (WGI, V-Dem), so the S–F correlation reflects the world rather than shared inputs.
7. **Add the leading, non-development signals** that the backtest says are missing: credit growth and current account (banking crises), leader age/tenure and personalism (succession), repression and Early Warning Project risk (atrocities), protests, external threat and alliances.
8. **Re-run the backtest on onsets and on a target weighted by severity** (conflict, coups and hyperinflation above income collapse), report AUC within income terciles, and use forward-chaining validation.
9. **Publish calibrated probabilities** ("chance of a major setback within 10 years") next to the score.

**Priority 3: make the 2050 horizon real (months)**

10. **Use diverging scenario projections** (SSP v3, IHME, CCKP high-emissions) and convergence-based growth projections instead of damped trends, and validate the projection step itself (2000 projection of 2025 vs 2025 actual).
11. **Test with real-time vintages** (IMF WEO historical forecasts, archived WGI releases) to bound the effect of data revisions.
12. **Give Flourishing an outcome that is not an input** (change in life evaluation, emigration, HDI change beyond its own components) before claiming it forecasts improvement.
13. **Refresh stale inputs:** Human Capital Index Plus (2026), recent PISA/TIMSS, recomputed fossil rents, EPR 2025 when released.

## Reproduce

```
python index/extract.py && python index/score.py && python index/backtest.py && python index/score.py
python index/evaluate.py      # ~4 minutes; writes data/derived/prospects/evaluation.json
```

Run on the 14-pillar version (commit `a008bb3`). The AI pillars are excluded from the backtest, so sections 1 and 3's backtest numbers are unaffected by them; the benchmark correlations and ranks in section 2 will shift slightly.
