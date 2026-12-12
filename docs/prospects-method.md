# Future prospects index: method

_December 2026. Code: `index/` (extract → network → backtest → score → export). Site page: "Future prospects" on the Observable site._

Every country gets two scores from 0 to 100 that look ahead to **2050**, plus an overall score:

- **Survivability (S):** how likely the country is to avoid a catastrophic setback (war, state collapse, coup spiral, default or hyperinflation, famine, unlivable heat or water stress, demographic decline, AI disruption, hostile neighbours without backing). Nine pillars, combined with a soft minimum so the weakest pillar dominates.
- **Flourishing (F):** how well people there will live (health, knowledge, income, freedom, wellbeing, innovation, environment, capacity to gain from AI). Eight pillars, combined with a geometric mean (as the HDI does), so strength in one cannot fully hide weakness in another.
- **Future Prospects (FP) = √(S × F).** A country needs both.

183 of 197 states are scored. Not scored for lack of data: Andorra, Eritrea, Micronesia, Liechtenstein, Monaco, Marshall Islands, Nauru, Palau, North Korea, San Marino, Tuvalu, Taiwan, Holy See, Kosovo (Taiwan and Kosovo are missing from most UN and World Bank series).

## Pillars and indicators

79 indicators from about 45 sources. The full list with direction, transform and projection rule is in [`index/indicators.yaml`](../index/indicators.yaml).

| Pillar | Indicators |
|---|---|
| S1 Peace and security | Deaths in organised violence per 100k, 5-year mean (UCDP); ViEWS forecast deaths, next 3 years; relations with neighbours (GPI) |
| S2 Political stability | WGI political stability; coup attempts in last 15 years (Powell & Thyne); ongoing autocratisation episode (V-Dem ERT); share in excluded ethnic groups (EPR); personalist rule, freedom from political killings and torture, mass mobilisation (V-Dem); regime consolidation, i.e. distance of V-Dem polyarchy from the unstable middle (PITF) |
| S3 State capacity | WGI government effectiveness; tax revenue % GDP; statistical performance (SPI); INFORM lack of coping capacity; pandemic and health security preparedness (GHS Index 2021) |
| S4 Macro-fiscal resilience | Government debt % GDP, 2031 forecast as projection (IMF WEO); interest % revenue; external debt service % exports; reserves in months of imports; inflation, 5-year median; private credit boom, 5-year rise in credit to GDP (WDI); fuels, ores and metals share of merchandise exports (WDI) |
| S5 Food, water and energy | Undernourishment; severe food insecurity; cereal import dependency (FAO); water stress, 2050 business-as-usual as projection (Aqueduct); net energy imports; fossil-fuel rents (transition risk) |
| S6 Climate and hazards | ND-GAIN vulnerability and readiness; INFORM natural hazard; mean temperature 2040–59 above 13 °C (CCKP, SSP2-4.5); population below 5 m elevation (CIESIN via WDI) |
| S7 Demography | Old-age dependency in 2050; population growth 2025–50 outside −0.3 to 1.2 %/yr; youth bulge in 2035; net emigration (UN WPP 2024) |
| F1 Health | Life expectancy, 2050 as projection (WPP); healthy life expectancy, UHC coverage (WHO); under-5 mortality (UN IGME) |
| F2 Knowledge | Harmonised learning outcomes, Human Capital Index (World Bank); mean years of schooling, 2050 SSP2 as projection (UNDP / Wittgenstein Centre) |
| F3 Prosperity | GDP per capita PPP; real growth, IMF 2026–31 forecast as projection; Economic Complexity and Growth Lab projection (Harvard); UNIDO industrial competitiveness; unemployment rate (ILO) |
| F4 Freedom and rule of law | V-Dem liberal democracy; rule of law (WGI and WJP, averaged); corruption (WGI and V-Dem, averaged); Fraser economic freedom |
| F5 Wellbeing and fairness | Life evaluation (World Happiness Report); Gini of disposable income (SWIID); Gender Inequality Index (UNDP); Women, Business and the Law; extreme poverty at $3.00 a day (World Bank PIP); intentional homicides per 100k (UNODC) |
| F6 Innovation | Global Innovation Index (WIPO); ICT Development Index (ITU); R&D % GDP; scientific papers per capita (OpenAlex) |
| F7 Environment | Environmental Performance Index (Yale); PM2.5 exposure; low-carbon share of electricity |
| S8 AI disruption exposure | Jobs in highly generative-AI-exposed occupations (see below); remotely deliverable service exports (ICT, business, finance), % of GDP (WDI); human capital and labour-market policies to absorb shocks (IMF AI Preparedness Index) |
| S9 External security and alliances | Backing from allies; pressure from rivals; security balance (see below). Relations from ATOP alliances, UN General Assembly voting (Bailey, Strezhnev & Voeten), interstate wars (UCDP/PRIO) and, for today, the Jev relations survey; weighted by power (WDI GDP PPP, SIPRI military spending), closeness (Natural Earth borders, IMF IMTS trade) and each partner's own prospects |
| F8 AI readiness and capacity | IMF AI Preparedness Index sub-indices for digital infrastructure, innovation and economic integration, and regulation and ethics; electricity generation per person (energy for compute) |

Composite indices (HDI, Legatum, SDG Index, Fragile States Index, INFORM Risk) are benchmarks only, never inputs.

## AI pillars

AI enters both scores, because it cuts both ways. **S8** asks how hard a country could be hit: how many of its jobs are in occupations where generative AI can do most tasks, how much of its foreign income comes from services that can be delivered remotely (the offshoring and business-process model), and how well its labour market can absorb a shock. **F8** asks how well placed it is to gain: digital infrastructure, innovation, regulation (all from the IMF AI Preparedness Index, 2023) and electricity per person as a proxy for capacity to run compute.

- **Job exposure** combines the ILO's refined generative-AI exposure index ([Gmyrek et al. 2025, ILO Working Paper 140](https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure); scores on [GitHub](https://github.com/pgmyrek/2025_GenAI_scores_ISCO08), CC BY 4.0) with each country's employment by ISCO-08 major group (ILOSTAT, latest year since 2015). For each major group, the share of its 4-digit occupations in exposure gradients 3 and 4 is: clerical support 69%, professionals 22%, technicians 12%, service and sales 3%, all others 0%. A country's exposure is its employment-weighted average. Global 4-digit scores are applied without country-specific 4-digit employment, so within-group differences between countries are not captured.
- **Not included, for lack of data:** dependence on foreign AI models and chips (no country-level dataset with wide coverage), and AI talent flows.
- **Not backtested:** the AI data start in 2023, so S8 and F8 keep their theory weight of 1 and the backtest results below are for the other 15 pillars.

**Effect on the ranking.** The rank correlation with the index without AI is 0.997, but it moves some countries. Small, open service economies fall most: Luxembourg (9th to 25th), Cyprus (34th to 48th), the Netherlands (14th to 24th), Ireland (7th to 16th) and Malta (32nd to 39th), because many of their jobs and much of their export income sit in exposed services. Large, diversified economies with strong AI readiness rise: the United States (38th to 28th), Australia (18th to 9th), New Zealand (12th to 4th), China (48th to 40th) and Canada (21st to 14th). Low-income, mostly agricultural countries have low exposure (high S8) but also low readiness (low F8), so they barely move. Because S8 is often the weakest Survivability pillar of rich countries, their absolute scores dropped by about 5 to 7 points (Denmark 88 to 82).

## Allies and rivals (S9)

A country's own indicators miss who stands with it and who stands against it. S9 adds that, weighting every other country by how much it could matter and by how well it will itself do (code: [`index/network.py`](../index/network.py)).

For each pair, **relation** R from −1 (hostile) to +1 (committed ally):

- 0.6 × formal pact (ATOP 5.1: defence pact 1, other pact 0.5). ATOP ends in 2018; 2018 is carried forward and NATO's later members (North Macedonia 2020, Finland 2023, Sweden 2024) are added.
- \+ 0.4 × UN General Assembly voting affinity (ideal-point distance, tanh of the distance below that year's median in standard deviations). Voting apart counts only a quarter, since it is weak evidence of rivalry (otherwise the US, which votes against most of the world on some issues, looks like a rival of Switzerland or Bhutan).
- − recent interstate war (UCDP/PRIO armed conflict type 2, both primary and secondary parties): −1 in the year of fighting, fading to 0 over 10 years.
- For the latest year (2025), this history is blended 50/50 with the Jev country-relations survey (robustness of how j sees i). Jev is directed; the other parts are symmetric.

**Weight** of country j for country i = power of j × closeness. Power is the mean of j's share of world GDP (PPP) and of world military spending. Closeness is the larger of geography, exp(−border distance / reach), where reach is 1,500 km and grows up to tenfold with power, so great powers count everywhere, and trade, j's share of i's goods trade (full weight at 15%).

**Partner quality** Q is j's Future Prospects score (FP / 100) from the index *without* S9 (to avoid circularity): as of 2000, 2005, 2010, 2015 and 2020 in backtest mode, and 2025 with all data. Unscored countries (Taiwan, North Korea, microstates) get 0.5.

Three indicators, then scored like any other:

- **Backing from allies** A = Σ weight × max(R, 0) × Q
- **Pressure from rivals** T = Σ weight × max(−R, 0) × Q
- **Security balance** = (own power × own Q + A) / (own power × own Q + A + T)

So a strong ally that will itself do well raises the score most, and a strong rival with good prospects lowers it most. The site lists each country's top five backers and rivals with their share of the total.

**Effect on the ranking.** Rank correlation with the index without S9: 0.997 for FP, 0.98 for S. Median FP rank change is 1 place; five countries move 10 or more. Countries facing a strong, hostile great power with little backing fall: Cuba (119th to 157th), Russia (79th to 95th), Belarus (52nd to 66th), China (40th to 54th; its rival total is dominated by the US) and Bhutan (59th to 68th). Remote US allies with China as the main rival lose a little (New Zealand 4th to 11th, Australia 9th to 14th, United States 28th to 32nd). Small countries in friendly neighbourhoods gain a few places (Switzerland 7th to 4th, Austria 11th to 8th, the Netherlands 24th to 22nd; much of Latin America and the Caribbean).

**Backtest.** On its own, S9 predicts setbacks moderately (AUC 0.69 for any setback, 0.62 for conflict; S1 alone: 0.69 and 0.84). The logistic fit gives it a weight similar to the other pillars, but adding it lowers the AUC of S slightly (0.78 to 0.77; conflict 0.79 to 0.75; out-of-sample with GDP and past events 0.84 to 0.82): its information overlaps with what S already has, and backing from strong allies did not save Syria or Yemen from collapse. Its nudged weight is 0.90. The 10-year backtest is a weak test of what S9 is for: external threats to 2050.

## Scoring

1. **Current value:** the latest observation within 5 years of 2025.
2. **Transform:** log for skewed quantities; caps where only one side matters (e.g. emigration); distance outside a healthy band for two-sided indicators (population growth, heat).
3. **Goalposts:** 0–100 against the 2.5th and 97.5th percentile of all countries 2000–2026, oriented so 100 is always better. Fixed goalposts keep scores comparable over time.
4. **Projection to 2050:** an official projection where one exists (WPP, Wittgenstein, IMF, Aqueduct, CCKP, ViEWS); otherwise the last 10 years' trend, damped so momentum halves every 10 years (≈ 11.9 years of full trend); otherwise today's value.
5. **Pillar score** = 0.6 × level + 0.4 × projection, averaging indicators within the pillar (indicators measuring the same concept are averaged first).
6. **S** = weighted power mean of the 8 S pillars with p = −2; **F** = geometric mean of the 8 F pillars. Pillars below 10 count as 10 in this step, so a single pillar near zero (an active war) pulls S down hard without zeroing it.
7. **FP** = √(S × F).

## Missing data and uncertainty

- A country is scored if at least 60% of indicators are observed and at most two of the 17 pillars are entirely missing (Cuba has no IMF macro or AI data; its S4 and S8 are fully imputed and flagged).
- Gaps are filled by chained-equation imputation (Bayesian ridge, 20 posterior draws) from the country's other indicators and its continent. In the risk pillars S1–S5, imputed values use the 25th percentile of the draws instead of the mean: missing data on violence or food insecurity is weak evidence of a problem.
- "Not applicable" is not imputed: external debt service is only reported for low and middle-income countries, and reserves are not scored for issuers of the main reserve currencies (USD, EUR, JPY, GBP, CHF).
- **Bands:** 1,000 Monte Carlo draws vary the imputation draw, pillar weights (±50%), the level/projection split (0.4–0.8) and p (−1 to −4). The site shows the 90% band of each country's rank.

## Validation

The index was rebuilt as of 2000, 2005, 2010 and 2015 with only data observed by then (no published projections; trends instead) and compared with the next 10 years: 721 country-origins.

**Survivability target:** a catastrophic setback within 10 years: armed violence ≥ 1,000 deaths in a year, a successful coup, inflation > 40%, life expectancy 2+ years below its previous peak (2020–22 excluded, as the pandemic hit everyone at once), or GDP per capita 20%+ below its previous peak. 42% of country-origins had one.

| Predictor | AUC (in sample) | AUC (leave-one-origin-out) |
|---|---|---|
| Survivability alone | 0.78 | 0.77 |
| Had an event in the previous 10 years | 0.76 | 0.74 |
| GDP per capita | 0.70 | |
| GDP per capita + past events | | 0.79 |
| GDP per capita + past events + S | | **0.83** |

By event type, S has AUC 0.73 for conflict, 0.74 for coups, 0.73 for income collapse, 0.68 for high inflation, 0.73 for life-expectancy drops. It does **not** predict banking and currency crises (AUC 0.32: rich, financially deep countries have more of them; Reinhart–Rogoff data) and only weakly predicts autocratisation onsets (0.54). Those two were reported separately rather than in the main target. The credit-boom indicator does predict banking crises on its own (AUC 0.62), but averaged into S4 it cannot overturn the development gradient. Those two were reported separately rather than in the main target.

Spot checks, S percentile among scored countries as of 2005 / 2010 (lower = flagged as riskier): Afghanistan 3/8, Myanmar 6/1, Syria 21/25, Ethiopia 24/37, Yemen 25/26, Mali 26/24, Sri Lanka 30/35, Libya 33/21, Venezuela 34/31, Ukraine 68/62. Ukraine's 2022 invasion was not foreseeable from its own indicators.

**Flourishing target:** a composite of life expectancy, log GDP per capita, schooling and liberal democracy 10 years later. F ranks that future level with ρ = 0.93 (today's level alone: 0.98, as levels persist), and adds a modest signal about which countries improve faster than their current level suggests (partial ρ = 0.11 with the 10-year change, controlling for today's level).

**Weights.** Both scores start from equal pillar weights. For S, a non-negative logistic fit on the backtest is blended 50/50 with equal weights; S5–S7 (resources, climate, demography) work over decades, which a 10-year backtest cannot judge, so they keep at least their theory weight. Result: S1 1.12, S2 1.32, S3 1.08, **S4 0.75**, S5 0.97, S6 0.94, S7 0.94, S9 0.88 (S8 not backtested, 1). For F, the fitted weights added little skill (partial ρ 0.11 → 0.14) and were unstable, so F keeps equal weights. The level/projection split (0.6) and p (−2) were kept: the backtest was flat across 0.4–1.0 and p from 0 to −4.

**Dimensions added after the review (12 December).** Ten indicators cover gaps the [evaluation](prospects-evaluation.md) found: personalism, repression and mass mobilisation (S2); pandemic preparedness (S3); credit booms and commodity export dependence (S4); coastal low-elevation population (S6); unemployment (F3); extreme poverty and homicide (F5). A current-account indicator was tried and dropped (no signal for any event type). Homicide was first put in S1, but averaging it with war deaths lifted countries at war (Ukraine, Israel) off the floor and lowered the backtest, so it sits in wellbeing as personal safety. With the additions, S predicts setbacks slightly better (AUC 0.768 → 0.777) and setbacks in countries without a recent one clearly better (onsets: 0.696 → 0.716). Several work for the event they target: repression predicts conflict (0.80 alone), mass mobilisation is the best single predictor of autocratisation onsets in the index (0.65), and credit booms predict banking crises (0.62). Coastal exposure and pandemic preparedness act over decades or lack early data and are kept on theory, as for S5–S7.

An independent review with extra checks (onsets, leakage probes, benchmarks, sensitivity) and prioritised recommendations is in [prospects-evaluation.md](prospects-evaluation.md).

## Known limitations

- **UCDP attributes deaths by location.** Deaths in the Gaza war are counted under Israel, which drives Israel's S1 to the floor.
- **Look-ahead in the backtest:** goalposts and imputation models use the full panel, and sources like WGI and WEO revise history. Backtest skill is an upper bound.
- **Late-starting sources** (Aqueduct, WJP, GII, ITU IDI, HCI, EPI, SPI, INFORM, ViEWS) are missing in early backtest years, so the backtest checks a reduced index.
- **Stale data:** learning outcomes and the Human Capital Index end in 2020; EPR in 2023; fossil rents in 2021; the GHS Index in 2021; low-elevation coastal population is a 2015 estimate (elevation is static, so it is carried forward).
- **The country-relations survey (Jev)** enters only S9, for the latest year, at half weight next to alliances, UN votes and wars. It is a model's opinion and somewhat dated (e.g. Assad-era Syria).
- **S9 simplifications:** ATOP ends in 2018 (only NATO enlargement is added since); one step of the network only (allies of allies do not count); overseas territories count as borders (France borders Brazil; the Netherlands is close to the US via the Caribbean); non-state threats and nuclear deterrence are not modelled.
- Dropped from the design for data reasons: Hanson–Sigman capacity (ends 2015), FEWS NET (42 countries only; FAO severe food insecurity used instead), BIS credit gap (about 44 countries; WDI private-credit growth used instead), GPI militarisation (ambiguous for survival), neighbour conflict from borders (GPI neighbour relations used instead), Ember (empty download; Our World in Data electricity mix used).

## Licence and sources

Only derived 0–100 scores are published (`explore/site-data/prospects*.parquet`), never raw source values. Because V-Dem is CC BY-SA and WHO GHO is CC BY-NC-SA, the published scores are licensed **CC BY-NC-SA 4.0**. TI's Corruption Perceptions Index (no derivatives) and UNU-WIDER revenue data (no redistribution) are not used.

| Source | Licence |
|---|---|
| ILO generative-AI exposure scores (WP 140); ILOSTAT employment by occupation | CC BY 4.0 |
| IMF AI Preparedness Index (2023) | free (IMF terms of use) |
| ATOP 5.1 alliances; UN General Assembly ideal points (Bailey, Strezhnev & Voeten, Harvard Dataverse); SIPRI military expenditure; IMF IMTS bilateral trade | free with citation (publisher terms) |
| UCDP/PRIO armed conflict | CC BY 4.0 |
| Natural Earth borders (country distances in `index/country_distances.csv.gz`) | public domain |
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
python index/distances.py /tmp/ne.geojson   # once; output committed (see the docstring for the download)
python index/extract.py && python index/network.py && python index/backtest.py && python index/score.py && python index/export.py
```

`network.py` computes partners' prospects with the index itself (without S9) and appends the S9 indicators; `score.py` reads the backtest's nudged weights.

The AI inputs are not yet in `scripts/download/sources.yaml`. They were fetched by hand on 2026-12-12 into `data/raw/imf_aipi/` (DataMapper API codes AI_PI, DI, HCLMP, IEI, RE, condensed to `aipi_2023.csv`), `data/raw/ilostat/` (EMP_TEMP_SEX_OCU_NB_A, condensed to `occupation_shares_latest.csv`: latest year since 2015, shares of ISCO-08 groups 0–9) and `data/raw/ilo_genai_exposure/` (the ILO GitHub repo).
