# Country trajectory index: dimensions, sources and how to combine them

_Research notes, December 2026. Goal: assemble high-quality country-level indices and datasets that help predict how a country will evolve, then combine them into our own composite._

> **Note on dimensions.** Your example list of dimensions didn't come through in the message. This doc proposes a full taxonomy (17 dimensions). When you send your list, we can map it onto this and mark which dimensions are "new". Sections marked **(often missed)** are the ones most people leave out.

---

## 0. Quick guide: the best default source per dimension

| # | Dimension | Best "backbone" source | Strong complements |
|---|-----------|------------------------|--------------------|
| 1 | Economy & growth | World Bank WDI, IMF WEO | Penn World Table, Maddison, Conference Board TED |
| 2 | Debt, finance & macro stability | IMF WEO / Fiscal Monitor, BIS | World Bank IDS, IMF DSA ratings, Laeven–Valencia crisis DB, Reinhart–Rogoff |
| 3 | Demography | UN World Population Prospects | Wittgenstein Centre, IHME/Lancet forecasts, UN DESA migration stock |
| 4 | Human capital & education | Barro–Lee / Wittgenstein attainment, World Bank HCI | PISA, Harmonized Learning Outcomes, TIMSS/PIRLS |
| 5 | Health | IHME GBD, WHO GHO | UN IGME (child mortality), UHC index, GHS Index |
| 6 | Governance & institutions | V-Dem, WGI | Freedom House, Bertelsmann BTI, Rule of Law Index (WJP) |
| 7 | Corruption & state capacity | WGI Control of Corruption, V-Dem | TI CPI, Hanson–Sigman state capacity, ICTD/UNU-WIDER tax data |
| 8 | Conflict, security & stability | UCDP, ACLED | Global Peace Index, Fragile States Index, SIPRI milex, Mass Mobilization data |
| 9 | Political risk & regime change **(often missed)** | V-Dem ERT (episodes), Powell–Thyne coups | Archigos (leaders), REIGN, NELDA (elections), Varieties of party data (V-Party) |
| 10 | Inequality & social cohesion | WID, SWIID | World Values Survey, Gallup World Poll, Ethnic Power Relations, Social Progress Index |
| 11 | Technology & innovation | WIPO Global Innovation Index | UNESCO R&D, WIPO patents, ITU ICT, Economic Complexity (Harvard Growth Lab) |
| 12 | Economic structure & complexity **(often missed)** | Harvard Atlas of Economic Complexity (ECI) | UN Comtrade/BACI, OEC, UNIDO CIP, ILO employment by sector |
| 13 | Energy & resources | Energy Institute Statistical Review, IEA | EIA international, World Bank natural-resource rents, USGS minerals, FAO AQUASTAT |
| 14 | Climate exposure & environment | ND-GAIN | Climate Action Tracker, EM-DAT disasters, Yale EPI, World Bank CCKP, Aqueduct water risk |
| 15 | Food & agriculture security **(often missed)** | FAOSTAT | IPC/Cadre Harmonisé, FEWS NET, Global Food Security Index (Economist Impact) |
| 16 | Geopolitics, alliances & external exposure **(often missed)** | UN voting (Voeten), ATOP alliances | KOF Globalisation Index, DOTS bilateral trade, SIPRI arms transfers, Lowy Asia Power Index, Correlates of War CINC |
| 17 | Business environment & openness | Fraser Economic Freedom of the World | Heritage Index, WB B-READY (successor to Doing Business), Chinn–Ito financial openness, WTO tariffs |

Also worth keeping as cross-cutting inputs: **data quality / statistical capacity** (World Bank SPI, nighttime-lights GDP checks), **subnational data** (Global Data Lab SHDI, GADM, Kontur/WorldPop), and **expectations** (IMF/consensus forecasts, sovereign ratings, CDS spreads, bond yields).

---

## 1. Source details by dimension

Legend: **Coverage** = countries / years. **Freq** = update frequency. **Access** = licence/cost. **Quality** = my assessment. **Predictive value** = what the literature or practice says it is good at forecasting.

### 1. Economy & growth
- **World Bank World Development Indicators (WDI).** ~217 economies, 1960–present, 1,400+ series. Freq: continuous, major updates several times a year. Access: CC BY 4.0, free API. Quality: good aggregator, but inherits national-statistics quality; many gaps for fragile states. Predictive: the default panel for growth regressions.
- **IMF World Economic Outlook (WEO).** ~196 economies, 1980–present plus **5-year forecasts**. Freq: April and October. Access: free. Quality: high, consistent. Predictive: forecasts themselves are a useful benchmark (and known to be optimistic for low-income countries and slow to call recessions).
- **Penn World Table (PWT 10.x/11).** ~183 countries, 1950–2019/2023. Freq: every few years. Access: free (CC BY). Quality: gold standard for PPP-comparable output, capital stock, TFP. Predictive: TFP and capital deepening for long-run growth.
- **Maddison Project.** GDP per capita back to 1820 or earlier. Useful for long-run convergence priors.
- **Conference Board Total Economy Database.** Productivity and labour data; free for academics with registration.
- **Nighttime lights (VIIRS/DMSP)** as a check on official GDP in autocracies (Martinez 2022 shows autocracies overstate growth).

### 2. Debt, finance & macro stability
- **IMF WEO / Fiscal Monitor / Global Debt Database.** General government debt, deficits, private debt; 190 countries, decades. Free.
- **World Bank International Debt Statistics (IDS).** External debt of ~120 low and middle-income countries, debt service, creditor composition (incl. China). Free.
- **BIS statistics.** Credit-to-GDP gap, property prices, debt service ratios for ~45 economies. The **credit-to-GDP gap is one of the best early warning indicators of banking crises** (Basel III uses it). Free.
- **IMF/WB Debt Sustainability Analysis (LIC-DSF) ratings.** Risk of debt distress for ~70 LICs; good forward-looking signal.
- **Laeven & Valencia Systemic Banking Crises DB; Reinhart–Rogoff crisis data.** Labels for backtesting crises.
- **Market signals:** sovereign ratings (S&P/Moody's/Fitch, licensing applies), CDS spreads, EMBI spreads (paid). Strong short-horizon predictors; prices already include a lot.
- **Chinn–Ito KAOPEN** (capital account openness), **IMF AREAER** for capital controls.

### 3. Demography
- **UN World Population Prospects (WPP 2024; check for a 2026 revision).** 237 countries/areas, 1950–2100, by age and sex, probabilistic projections. Every 2 years. Free (CC BY 3.0 IGO). Quality: the reference. Predictive: very high for the next 20–30 years for working-age population, dependency ratios and ageing, because tomorrow's adults are already born.
- **Wittgenstein Centre Human Capital Data Explorer.** Population projections by age, sex **and education** to 2100 under SSP scenarios. Free. Very useful because education changes fertility and growth.
- **IHME population forecasts (Lancet 2020, 2024 updates).** Alternative with faster fertility decline; good for a scenario range.
- **UN DESA International Migrant Stock; World Bank remittances; UNHCR refugee data.** Migration flows are the most uncertain part of demographic forecasts.
- Derived metrics with known predictive value: **youth bulge** (15–24 share of adults; linked to conflict risk), **median age** (linked to democratic stability), **old-age dependency** (fiscal pressure), **demographic dividend window**.

> DHS (Demographic and Health Surveys) lost USAID funding in 2025, which interrupted ongoing surveys in about two dozen countries. Expect more gaps in fertility, child health and household data for low-income countries from 2025 on.

### 4. Human capital & education
- **Barro–Lee Educational Attainment** (146 countries, 1950–2015, 5-year) and **Wittgenstein** attainment (to 2100). Free.
- **World Bank Human Capital Index (HCI).** ~174 countries, 2010/2017/2018/2020 editions. Combines survival, learning-adjusted years of schooling, health.
- **Harmonized Learning Outcomes (HLO; Angrist, Patrinos et al.).** Puts PISA, TIMSS, PIRLS and regional tests on one scale for ~160 countries. **Learning quality predicts growth much better than years of schooling** (Hanushek & Woessmann).
- **PISA (OECD).** ~80 countries, every 3 years (2022 latest results; 2025 results due late 2026/2027). Free microdata. Mostly middle and high-income.
- **TIMSS / PIRLS (IEA).** Broader coverage of maths, science, reading.
- **UNESCO UIS.** Enrolment, spending, teachers. Free.

### 5. Health
- **IHME Global Burden of Disease (GBD).** 204 countries, 1990–present, causes of death and DALYs, plus forecasts to 2050. Free for non-commercial use (registration).
- **WHO Global Health Observatory.** Life expectancy, healthy life expectancy, UHC service coverage index. Free.
- **UN IGME** child mortality estimates. Free. Child mortality is one of the strongest single predictors of political instability (Goldstone et al. 2010 PITF model).
- **Global Health Security Index** (2019, 2021) for pandemic preparedness. Infrequent.

### 6. Governance & institutions
- **V-Dem (Varieties of Democracy, v16 released 2026).** 202 countries, 1789–present, 500+ indicators and indices (electoral, liberal, participatory democracy, rule of law, civil liberties). Annual (March). Free, CC BY-SA. Quality: best available; expert-coded with measurement models and confidence intervals. Predictive: V-Dem's own ERT dataset (episodes of autocratization/democratization) and its forecasting work; liberal-democracy level and trend predict both conflict and growth stability.
- **Worldwide Governance Indicators (WGI, World Bank).** ~214 economies, 1996–present, six dimensions (voice, stability, effectiveness, regulatory quality, rule of law, corruption). Annual. Free. **Note: methodology was revised in 2025** (new 0–100 score alongside the old estimate, source changes), so check comparability across vintages. Quality: aggregate of perception sources; wide confidence intervals; slow-moving.
- **Freedom House – Freedom in the World.** 195 countries + territories, 1973–present. Annual. Free. Still publishing in 2026 despite US funding cuts. Quality: transparent sub-scores; some critique of US-centric bias.
- **Bertelsmann Transformation Index (BTI).** 137 developing/transition countries, every 2 years since 2006. Good on governance quality and economic transformation.
- **World Justice Project Rule of Law Index.** ~142 countries, annual, survey-based.
- **Polity V.** Historic (1800–2018) and no longer updated in practice. Use for backtests only; use V-Dem for current data.
- **Lexical Index of Electoral Democracy, Boix–Miller–Rosato** (binary democracy) as robust alternative codings.

### 7. Corruption & state capacity
- **TI Corruption Perceptions Index.** 180 countries, annual; comparable since 2012. Free for non-commercial use.
- **WGI Control of Corruption / Government Effectiveness; V-Dem corruption indices.**
- **Hanson & Sigman state capacity index**; **Bureaucratic Quality from ICRG** (paid, PRS Group, monthly since 1984; widely used in research and very predictive of investment risk).
- **UNU-WIDER Government Revenue Dataset.** Tax/GDP is a hard (non-perception) measure of state capacity.
- **World Bank Statistical Performance Indicators (SPI).** Statistical capacity, also signals data reliability.

### 8. Conflict, security & stability
- **UCDP (Uppsala Conflict Data Program).** Global, 1946–present (georeferenced events 1989–). Annual plus monthly candidate events. Free. The academic standard.
- **ACLED.** Near real-time political violence and protest events, global coverage since 2018–2020 (Africa since 1997). Free for non-commercial use with registration; licence restrictions on redistribution.
- **ViEWS (Uppsala/PRIO).** Published monthly **forecasts** of conflict fatalities 1–36 months ahead at country and grid level. Directly useful as an input or benchmark.
- **Global Peace Index (IEP).** 163 countries, annual since 2008. Composite of 23 indicators. Free.
- **Fragile States Index (Fund for Peace).** 178 countries, annual since 2005; 12 indicators (cohesion, economic, political, social). Free. Good descriptive tool; some circularity (scores move after events).
- **SIPRI Military Expenditure and Arms Transfers.** 1949/1950–present. Free.
- **Mass Mobilization Project, NAVCO** (protest/civil resistance).
- **Global Terrorism Database (START).** Through 2020/2021.

### 9. Political risk & regime change **(often missed)**
Much of "how a country evolves" is about discontinuities. These datasets give event labels and leading signals:
- **V-Dem Episodes of Regime Transformation (ERT).**
- **Powell & Thyne coup dataset** (1950–present, updated). **Cline Center Coup d'État Project.**
- **Archigos / REIGN** (leader tenure, regime type, irregular exits). REIGN went dormant around 2021; use with care.
- **NELDA** (election characteristics), **V-Party** (party populism, illiberalism).
- **Political Instability Task Force (PITF/Goldstone) model** variables: regime type (partial democracy with factionalism), infant mortality, neighbours in conflict, state-led discrimination. Classic ~80% accuracy two years out on instability onsets.

### 10. Inequality & social cohesion
- **World Inequality Database (WID).** Top income and wealth shares, ~180 countries. Free.
- **SWIID (Solt).** Standardized Gini, 199 countries, 1960–present, with uncertainty.
- **World Bank PIP** (poverty and inequality).
- **World Values Survey / European Values Study.** Interpersonal trust, values; waves every ~5 years, ~100 countries. Trust correlates with growth and institutional quality.
- **Gallup World Poll.** ~140 countries annual, life satisfaction, confidence in institutions, migration intentions. Paid microdata; headline data in World Happiness Report (free).
- **Ethnic Power Relations (EPR, ETH Zürich).** Politically relevant ethnic groups and exclusion, 1946–present. Excluded groups are a strong conflict predictor.
- **Social Progress Index**, **Gender Inequality Index (UNDP)**, **WEF Global Gender Gap**, **WBL (Women, Business and the Law)**.

### 11. Technology & innovation
- **WIPO Global Innovation Index (GII).** ~130–139 economies, annual, 80 indicators. Free. Composite; good structure but input-heavy.
- **UNESCO UIS R&D spending and researchers; WIPO patent statistics; OECD MSTI** (OECD-only).
- **ITU** internet, mobile, broadband; **Oxford Insights Government AI Readiness Index**; **Stanford AI Index** (country AI activity).
- **Scimago / OpenAlex** scientific output per country (OpenAlex is free and open).

### 12. Economic structure & complexity **(often missed)**
- **Harvard Growth Lab Atlas of Economic Complexity (ECI).** ~133 countries, 1995–present (SITC back to 1962), plus **growth projections to 10 years**. Free. **ECI is one of the best single predictors of medium-term growth**; Hausmann et al. show it beats many standard indicators.
- **BACI (CEPII) / UN Comtrade** bilateral trade. BACI is cleaned and free for research.
- **UNIDO Competitive Industrial Performance; ILO sectoral employment; natural-resource rents (WDI).** Resource dependence and export concentration are risk factors.

### 13. Energy & resources
- **Energy Institute Statistical Review of World Energy** (formerly BP). Annual, 1965–present, production, consumption, reserves by fuel. Free.
- **IEA World Energy Balances.** Comprehensive but largely paid; some free highlights.
- **US EIA International.** Free API.
- **Ember** electricity data (free, CC BY) for renewables transition speed.
- **USGS Mineral Commodity Summaries** for critical minerals.
- **FAO AQUASTAT** water resources; **WRI Aqueduct** water stress projections.

### 14. Climate exposure & environment
- **ND-GAIN Country Index (Notre Dame).** 192 countries, 1995–present (annual, lagged ~2 years). Vulnerability and readiness. Free.
- **World Bank Climate Change Knowledge Portal; CMIP6 downscaled projections** for temperature and precipitation by country to 2100.
- **EM-DAT (CRED).** Disaster events since 1900. Free for non-commercial use.
- **INFORM Risk Index (EU JRC).** Humanitarian crisis and disaster risk, 191 countries, annual, with a sub-index for climate. Free. Also an **INFORM Warning** product.
- **Yale Environmental Performance Index (EPI).** Biennial, 180 countries.
- **Climate Action Tracker**, **Climate Watch (WRI)** emissions and policy ambition. Relevant for transition risk for fossil exporters.

### 15. Food & agriculture security **(often missed)**
- **FAOSTAT.** Production, trade, food balance sheets, prices, 245 countries since 1961. Free.
- **IPC / Cadre Harmonisé.** Acute food insecurity phases for ~50 at-risk countries.
- **FEWS NET.** Food security outlooks, 8-month projections. (Hit by US funding cuts in 2025; check status.)
- **Global Food Security Index (Economist Impact).** 113 countries; free registration.
- Food import dependence and food price shocks have a documented link to unrest (e.g. Bellemare 2015).

### 16. Geopolitics, alliances & external exposure **(often missed)**
- **UN General Assembly voting data (Voeten; Bailey–Strezhnev–Voeten ideal points).** Annual alignment with US/China/Russia. Free.
- **ATOP (Alliance Treaty Obligations and Provisions)** and **COW formal alliances.** Free.
- **COW National Material Capabilities (CINC)** composite of power. Free, updated irregularly.
- **Lowy Institute Asia Power Index** (27 Asia-Pacific countries), **Global Firepower** (lower quality).
- **KOF Globalisation Index (ETH).** 200 countries, 1970–present; economic, social, political globalisation. Free.
- **IMF DOTS / Direction of Trade, CPIS** (portfolio exposure), **AidData** (Chinese development finance), **Global Sanctions Data Base (GSDB)**.

### 17. Business environment & openness
- **Fraser Economic Freedom of the World.** 165 countries, 1970–present. Free. Sub-areas (size of government, legal system, sound money, trade, regulation).
- **Heritage Index of Economic Freedom.** 184 countries since 1995.
- **World Bank B-READY.** Successor to the discontinued Doing Business (data irregularities led to cancellation in 2021); first edition 2024, expanding coverage. Don't mix with old Doing Business series.

### Cross-cutting composites (useful benchmarks, not building blocks)
- **UNDP Human Development Index (HDI)** and inequality-adjusted IHDI. 193 countries, 1990–present, annual (the 2025 report showed the slowest progress in 35 years). Good benchmark target; only 3 components, so use its parts directly.
- **Social Progress Index**, **Legatum Prosperity Index** (discontinued after 2023), **SDG Index (SDSN)**.
- **Our World in Data** and **QoG (Quality of Government) Standard Dataset, Gothenburg**. QoG merges ~2,000 variables from most sources above into one country-year panel, free. **This is the fastest way to start**: one download gives V-Dem, WGI, FH, Polity, WDI, PWT, and more already aligned by country code.

---

## 2. How to combine them into our own index

### 2.1 Decide what we predict first
A composite index is only "grounded" if it is tuned to an outcome. Pick explicit targets and horizons, for example:
- **Growth**: real GDP per capita growth over 5 and 10 years.
- **Human development**: change in HDI components or life expectancy over 10 years.
- **Instability**: onset of conflict, coup, irregular leader exit, or sovereign default within 1–3 years.
- **Regime trajectory**: change in V-Dem liberal democracy index over 5 years.

Different targets need different weights. One "overall" index can be the average of target-specific sub-scores.

### 2.2 Build the panel
1. **Country keys:** ISO3 codes; handle successor states (USSR, Yugoslavia, Sudan/South Sudan) with a crosswalk (QoG and the `countrycode` R/Python package do this).
2. **Vintage discipline:** store the value as it was **known at the time** where possible (IMF WEO archive vintages, WGI old releases, V-Dem older versions). Revised data leaks the future into backtests.
3. **Release lags:** many indices for year *t* are published in *t+1* or *t+2*. Shift features so a forecast at time *t* only uses what was published by *t*.
4. **Missing data:** multiple imputation (e.g. Amelia, MICE) or model-based (a latent factor model handles missingness natively). Record a coverage flag; don't let imputed values carry full weight.

### 2.3 Normalize
- **Z-scores per indicator** (over the full panel, not per year, so levels stay comparable across time), or **min–max against fixed goalposts** (as HDI does) so scores don't shift when new countries enter.
- **Log-transform** skewed variables (GDP per capita, deaths, debt).
- **Winsorize** at the 1st/99th percentile.
- **Orient** every indicator so "higher = better" for the target.
- Convert to **levels, changes (momentum) and volatility**, since the trend often predicts better than the level.

### 2.4 Aggregate within a dimension
Options, from simplest to most principled:
1. **Equal weights** inside a dimension. Surprisingly hard to beat, very transparent.
2. **PCA / factor analysis** to extract one latent factor per dimension (good for correlated perception indices like WGI + CPI + V-Dem corruption).
3. **Bayesian latent variable model** (the V-Dem and WGI approach) that gives each country a score **with uncertainty**, weighting sources by their estimated reliability.

Use **geometric means** across dimensions if you want weak dimensions to pull a country down (no full substitutability), as HDI does.

### 2.5 Weight across dimensions
- **Expert/normative weights**: transparent, but arbitrary.
- **Data-driven (supervised) weights**: fit the target with regularized regression (ridge/lasso/elastic net) or gradient boosting, then read off importances (SHAP). Constrain to non-negative weights to keep it interpretable.
- **Hybrid** (recommended): priors from theory, updated by the data, e.g. a Bayesian regression with informative priors, or ridge shrinkage towards equal weights.
- Report the **sensitivity**: how rankings change under alternative weights (the OECD/JRC *Handbook on Constructing Composite Indicators* method).

### 2.6 Leading vs lagging vs structural
Tag each indicator, because they play different roles:
| Type | Examples | Role |
|------|----------|------|
| **Structural / slow** | demography, education attainment, institutions, economic complexity, climate exposure, geography | Sets the long-run trajectory and "potential" |
| **Leading / fast** | credit gap, debt service, food prices, protests (ACLED), V-Dem autocratization trend, election calendar, bond spreads, migration intentions | Signals turning points 1–3 years out |
| **Lagging / outcome** | GDP level, HDI, life expectancy, FSI | Useful as targets or as momentum, not as early warnings |

A practical architecture: **structural score** (where the country is heading in 10–20 years) **plus a risk overlay** (probability of a discontinuity in the next 1–3 years).

### 2.7 Validate by backtesting
- **Rolling-origin (walk-forward) evaluation:** train on data up to year *t*, predict *t+h*, roll forward. Never random k-fold on panel data.
- **Leave-country-out / leave-region-out** tests to check the model generalises rather than memorises.
- **Baselines to beat:** persistence (no change), regional average, IMF WEO forecast, HDI or V-Dem alone, ViEWS for conflict.
- **Metrics:** RMSE/MAE for continuous targets; Brier score, AUC-PR, and calibration plots for rare events (coups, defaults, conflict onset).
- **Known hard cases** to sanity-check: Venezuela 2013–2019, Arab Spring 2011, Sri Lanka 2022 default, Ethiopia 2020, Russia 2022, Bangladesh 2024. Did the index flag them in advance?

### 2.8 Known pitfalls
- **Circularity:** some indices (FSI, GPI) partly encode the outcomes we want to predict. Use them as benchmarks or ensure their components aren't the target.
- **Perception halo:** governance perception indices rise with GDP; control for income or the model just relearns GDP.
- **Collinearity:** many governance indices measure the same latent thing. Collapse them first.
- **Survivorship / coverage bias:** fragile states have the worst data exactly when they matter most.
- **Regime shifts in data:** WGI 2025 methodology change, Doing Business → B-READY, Polity → V-Dem, DHS funding loss 2025.

---

## 3. Suggested next steps
1. Start from the **QoG Standard Dataset (time-series)** plus **V-Dem**, **WDI**, **WPP**, **UCDP**, **ECI**, **ND-GAIN** for a first panel (all free, API or bulk download).
2. Pick 2–3 explicit targets (e.g. 10-year GDP per capita growth, 5-year change in V-Dem LDI, instability onset within 2 years).
3. Build a v0 index with equal weights within and across dimensions; backtest vs. persistence.
4. Iterate to supervised hybrid weights and an uncertainty-aware latent model.

## Key references
- OECD/JRC (2008), *Handbook on Constructing Composite Indicators*.
- Goldstone et al. (2010), "A Global Model for Forecasting Political Instability", *AJPS*.
- Hausmann, Hidalgo et al., *The Atlas of Economic Complexity*.
- Hanushek & Woessmann (2015), *The Knowledge Capital of Nations*.
- Hegre et al., ViEWS forecasting system papers.
- Schularick & Taylor (2012) and BIS work on credit booms as crisis predictors.
- Martinez (2022), "How Much Should We Trust the Dictator's GDP Growth Estimates?", *JPE*.

## Status checks done for this draft (Dec 2026)
- V-Dem v16 released 2026: https://v-dem.net/release-statement-for-v16-of-the-v-dem-dataset/
- WGI 2025 methodology revision: https://www.worldbank.org/en/publication/worldwide-governance-indicators/project-updates
- Freedom in the World 2026 published: https://freedomhouse.org/fiw
- DHS program termination impact: https://ourworldindata.org/demographic-health-surveys-risk
- Polity project page (no updates since Polity V, 2018): https://systemicpeace.org/polityproject.html
- UNDP HDR 2025: https://www.undp.org/press-releases/human-development-progress-slows-35-year-low-according-un-development-programme-report
- UN WPP 2024 dataset: https://www.un.org/development/desa/pd/world-population-prospects-2024

Coverage numbers and update frequencies are from source documentation as I know it; spot-check before relying on exact figures.
