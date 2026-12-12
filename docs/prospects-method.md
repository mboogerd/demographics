# Future prospects index: method

_December 2026. Code: `index/` (extract → score → backtest → export). Site page: "Future prospects" on the Observable site._

Every country gets two scores from 0 to 100 that look ahead to **2050**, plus an overall score:

- **Survivability (S):** how likely the country is to avoid a catastrophic setback (war, state collapse, coup spiral, default or hyperinflation, famine, unlivable heat or water stress, demographic decline). Seven pillars, combined with a soft minimum so the weakest pillar dominates.
- **Flourishing (F):** how well people there will live (health, knowledge, income, freedom, wellbeing, innovation, environment). Seven pillars, combined with a geometric mean (as the HDI does), so strength in one cannot fully hide weakness in another.
- **Future Prospects (FP) = √(S × F).** A country needs both.

183 of 197 states are scored. Not scored for lack of data: Andorra, Eritrea, Micronesia, Liechtenstein, Monaco, Marshall Islands, Nauru, Palau, North Korea, San Marino, Tuvalu, Taiwan, Holy See, Kosovo (Taiwan and Kosovo are missing from most UN and World Bank series).

## Pillars and indicators

61 indicators from 35 sources. The full list with direction, transform and projection rule is in [`index/indicators.yaml`](../index/indicators.yaml).

| Pillar | Indicators |
|---|---|
| S1 Peace and security | Deaths in organised violence per 100k, 5-year mean (UCDP); ViEWS forecast deaths, next 3 years; relations with neighbours (GPI) |
| S2 Political stability | WGI political stability; coup attempts in last 15 years (Powell & Thyne); ongoing autocratisation episode (V-Dem ERT); share in excluded ethnic groups (EPR); regime consolidation, i.e. distance of V-Dem polyarchy from the unstable middle (PITF) |
| S3 State capacity | WGI government effectiveness; tax revenue % GDP; statistical performance (SPI); INFORM lack of coping capacity |
| S4 Macro-fiscal resilience | Government debt % GDP, 2031 forecast as projection (IMF WEO); interest % revenue; external debt service % exports; reserves in months of imports; inflation, 5-year median |
| S5 Food, water and energy | Undernourishment; severe food insecurity; cereal import dependency (FAO); water stress, 2050 business-as-usual as projection (Aqueduct); net energy imports; fossil-fuel rents (transition risk) |
| S6 Climate and hazards | ND-GAIN vulnerability and readiness; INFORM natural hazard; mean temperature 2040–59 above 13 °C (CCKP, SSP2-4.5) |
| S7 Demography | Old-age dependency in 2050; population growth 2025–50 outside −0.3 to 1.2 %/yr; youth bulge in 2035; net emigration (UN WPP 2024) |
| F1 Health | Life expectancy, 2050 as projection (WPP); healthy life expectancy, UHC coverage (WHO); under-5 mortality (UN IGME) |
| F2 Knowledge | Harmonised learning outcomes, Human Capital Index (World Bank); mean years of schooling, 2050 SSP2 as projection (UNDP / Wittgenstein Centre) |
| F3 Prosperity | GDP per capita PPP; real growth, IMF 2026–31 forecast as projection; Economic Complexity and Growth Lab projection (Harvard); UNIDO industrial competitiveness |
| F4 Freedom and rule of law | V-Dem liberal democracy; rule of law (WGI and WJP, averaged); corruption (WGI and V-Dem, averaged); Fraser economic freedom |
| F5 Wellbeing and fairness | Life evaluation (World Happiness Report); Gini of disposable income (SWIID); Gender Inequality Index (UNDP); Women, Business and the Law |
| F6 Innovation | Global Innovation Index (WIPO); ICT Development Index (ITU); R&D % GDP; scientific papers per capita (OpenAlex) |
| F7 Environment | Environmental Performance Index (Yale); PM2.5 exposure; low-carbon share of electricity |

Composite indices (HDI, Legatum, SDG Index, Fragile States Index, INFORM Risk) are benchmarks only, never inputs.

## Scoring

1. **Current value:** the latest observation within 5 years of 2025.
2. **Transform:** log for skewed quantities; caps where only one side matters (e.g. emigration); distance outside a healthy band for two-sided indicators (population growth, heat).
3. **Goalposts:** 0–100 against the 2.5th and 97.5th percentile of all countries 2000–2026, oriented so 100 is always better. Fixed goalposts keep scores comparable over time.
4. **Projection to 2050:** an official projection where one exists (WPP, Wittgenstein, IMF, Aqueduct, CCKP, ViEWS); otherwise the last 10 years' trend, damped so momentum halves every 10 years (≈ 11.9 years of full trend); otherwise today's value.
5. **Pillar score** = 0.6 × level + 0.4 × projection, averaging indicators within the pillar (indicators measuring the same concept are averaged first).
6. **S** = weighted power mean of the 7 S pillars with p = −2; **F** = geometric mean of the 7 F pillars. Pillars below 10 count as 10 in this step, so a single pillar near zero (an active war) pulls S down hard without zeroing it.
7. **FP** = √(S × F).

## Missing data and uncertainty

- A country is scored if at least 60% of indicators are observed and at most one pillar is entirely missing (Cuba and Syria have no IMF macro data; their S4 is fully imputed and flagged).
- Gaps are filled by chained-equation imputation (Bayesian ridge, 20 posterior draws) from the country's other indicators and its continent. In the risk pillars S1–S5, imputed values use the 25th percentile of the draws instead of the mean: missing data on violence or food insecurity is weak evidence of a problem.
- "Not applicable" is not imputed: external debt service is only reported for low and middle-income countries, and reserves are not scored for issuers of the main reserve currencies (USD, EUR, JPY, GBP, CHF).
- **Bands:** 1,000 Monte Carlo draws vary the imputation draw, pillar weights (±50%), the level/projection split (0.4–0.8) and p (−1 to −4). The site shows the 90% band of each country's rank.

## Validation

The index was rebuilt as of 2000, 2005, 2010 and 2015 with only data observed by then (no published projections; trends instead) and compared with the next 10 years: 714 country-origins.

**Survivability target:** a catastrophic setback within 10 years: armed violence ≥ 1,000 deaths in a year, a successful coup, inflation > 40%, life expectancy 2+ years below its previous peak (2020–22 excluded, as the pandemic hit everyone at once), or GDP per capita 20%+ below its previous peak. 42% of country-origins had one.

| Predictor | AUC (in sample) | AUC (leave-one-origin-out) |
|---|---|---|
| Survivability alone | 0.78 | 0.78 |
| Had an event in the previous 10 years | 0.76 | 0.74 |
| GDP per capita | 0.70 | |
| GDP per capita + past events | | 0.78 |
| GDP per capita + past events + S | | **0.84** |

By event type, S has AUC 0.79 for conflict, 0.76 for coups, 0.74 for income collapse, 0.71 for high inflation, 0.66 for life-expectancy drops. It does **not** predict banking and currency crises (AUC 0.34: rich, financially deep countries have more of them; Reinhart–Rogoff data) and only weakly predicts autocratisation onsets (0.59). Those two were reported separately rather than in the main target.

Spot checks, S percentile among scored countries as of 2005 / 2010 (lower = flagged as riskier): Afghanistan 1/1, Myanmar 6/4, Syria 13/30, Yemen 14/14, Venezuela 16/21, Ethiopia 22/23, Mali 27/18, Libya 33/18, Sri Lanka 50/33, Ukraine 67/52. Ukraine's 2022 invasion was not foreseeable from its own indicators.

**Flourishing target:** a composite of life expectancy, log GDP per capita, schooling and liberal democracy 10 years later. F ranks that future level with ρ = 0.93 (today's level alone: 0.98, as levels persist), and adds a modest signal about which countries improve faster than their current level suggests (partial ρ = 0.11 with the 10-year change, controlling for today's level).

**Weights.** Both scores start from equal pillar weights. For S, a non-negative logistic fit on the backtest is blended 50/50 with equal weights; S5–S7 (resources, climate, demography) work over decades, which a 10-year backtest cannot judge, so they keep at least their theory weight. Result (mean 1): S1 1.16, S2 1.09, S3 1.12, **S4 0.50**, S5 1.03, S6 1.18, S7 0.94. For F, the fitted weights added little skill (partial ρ 0.11 → 0.14) and were unstable, so F keeps equal weights. The level/projection split (0.6) and p (−2) were kept: the backtest was flat across 0.4–1.0 and p from 0 to −4.

## Known limitations

- **UCDP attributes deaths by location.** Deaths in the Gaza war are counted under Israel, which drives Israel's S1 to the floor.
- **Look-ahead in the backtest:** goalposts and imputation models use the full panel, and sources like WGI and WEO revise history. Backtest skill is an upper bound.
- **Late-starting sources** (Aqueduct, WJP, GII, ITU IDI, HCI, EPI, SPI, INFORM, ViEWS) are missing in early backtest years, so the backtest checks a reduced index.
- **Stale data:** learning outcomes and the Human Capital Index end in 2020; EPR in 2023; fossil rents in 2021.
- **The country-relations survey (Jev)** is deliberately left out: it is a model's opinion and dated (e.g. Assad-era Syria).
- Dropped from the design for data reasons: Hanson–Sigman capacity (ends 2015), FEWS NET (42 countries only; FAO severe food insecurity used instead), BIS credit gap (about 44 countries), GPI militarisation (ambiguous for survival), neighbour conflict from borders (GPI neighbour relations used instead), Ember (empty download; Our World in Data electricity mix used).

## Licence and sources

Only derived 0–100 scores are published (`explore/site-data/prospects*.parquet`), never raw source values. Because V-Dem is CC BY-SA and WHO GHO is CC BY-NC-SA, the published scores are licensed **CC BY-NC-SA 4.0**. TI's Corruption Perceptions Index (no derivatives) and UNU-WIDER revenue data (no redistribution) are not used.

| Source | Licence |
|---|---|
| World Bank WDI, WGI, IDS, SPI, HCI, WBL; UN WPP, IGME; UNDP HDR; ND-GAIN; INFORM; Aqueduct; CCKP; ViEWS; UCDP; OpenAlex; OWID / Energy Institute; Yale EPI; WIPO GII; Harvard Growth Lab; SWIID; FAOSTAT | CC BY / CC BY-IGO / CC0 (cite) |
| V-Dem v16 and ERT | CC BY-SA 4.0 |
| WHO GHO | CC BY-NC-SA 3.0 IGO |
| Global Peace Index | free non-commercial (cite IEP) |
| IMF WEO / DataMapper; ITU; UNIDO CIP; WJP; Fraser EFW; World Happiness Report; Powell & Thyne; EPR | free with citation (publisher terms) |

## Reproduce

```
python scripts/download/fetch.py          # raw data into data/raw/ (gitignored)
explore/.venv/bin/python explore/build/to_parquet.py   # WDI and V-Dem as Parquet
pip install -r index/requirements.txt
python index/extract.py && python index/score.py && python index/backtest.py && python index/score.py && python index/export.py
```

`score.py` runs twice because it reads the backtest's nudged weights.
