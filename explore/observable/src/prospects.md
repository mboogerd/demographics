---
title: Future prospects
---

# Future prospects index

Every country gets two scores from 0 to 100, looking ahead to **2050**.
**Survivability (S)** measures the chance of avoiding a catastrophic setback (war, state collapse,
economic or fiscal crisis, famine, unlivable climate, demographic decline); its weakest pillar counts most.
**Flourishing (F)** measures how well people will live (health, knowledge, income, freedom, wellbeing,
innovation, environment), combined like the HDI. Both include AI: **S8** measures exposure to AI disruption
(jobs in highly generative-AI-exposed occupations, dependence on remotely deliverable service exports, minus labour-market cushions)
and **F8** the capacity to gain from it (IMF AI Preparedness sub-indices, electricity for compute).
**S9** looks outward: backing from allies and pressure from rivals, each weighted by that country's power, how close it is
(borders, reach, trade) and its *own* future prospects, so a strong ally that will itself do well counts most, and so does a strong rival.
Relations come from alliances (ATOP), UN voting, recent interstate wars (UCDP) and, for today, the Jev relations survey.
**Future Prospects = √(S × F).**
Each pillar blends today's level (60%) with a projection to 2050 (40%), using official projections where they exist.
Method, sources and backtest: [docs/prospects-method.md](https://github.com/mboogerd/demographics/blob/main/docs/prospects-method.md).

```js
const world = await FileAttachment("data/countries-110m.json").json();
const countries = topojson.feature(world, world.objects.countries);
const scores = (await FileAttachment("data/prospects.parquet").parquet()).toArray().map(d => d.toJSON());
const indRows = (await FileAttachment("data/prospects_indicators.parquet").parquet()).toArray().map(d => d.toJSON());
const meta = await FileAttachment("data/prospects_meta.json").json();
const byIso = new Map(scores.map(d => [d.iso3, d]));
const nameOf = iso => byIso.get(iso)?.name ?? iso;
const BLUES = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"];
const SCORE = {type: "linear", domain: [20, 50, 80], range: [BLUES[0], BLUES[2], BLUES[4]], clamp: true, interpolate: "rgb"};
const METRICS = {FP: "Future Prospects", S: "Survivability", F: "Flourishing",
  ...Object.fromEntries(Object.entries(meta.pillars).map(([k, v]) => [k, `${k} ${v.label}`]))};
const fmt = v => v == null ? "–" : v.toFixed(0);
```

```js
const metric = view(Inputs.select(Object.keys(METRICS), {label: "Colour the map by", value: "FP", format: k => METRICS[k]}));
```

```js
const focus = Mutable("NLD");
const setFocus = iso => { if (byIso.has(iso)) focus.value = iso; };
```

<div class="card">

```js
{
  const rankKey = ["FP", "S", "F"].includes(metric) ? `${metric}_rank` : null;
  const m = Plot.plot({
    title: `${METRICS[metric]}, 0–100 (higher is better)`,
    subtitle: "Hover for scores, click a country to see what drives it. Grey: not enough data.",
    width, height: width * 0.48, projection: "equal-earth",
    color: {...SCORE, legend: true, label: METRICS[metric]},
    marks: [
      Plot.geo(countries, {fill: d => byIso.get(d.properties.iso3)?.[metric] ?? null, stroke: "white", strokeWidth: 0.5}),
      Plot.geo(countries.features.filter(d => d.properties.iso3 === focus), {stroke: "currentColor", strokeWidth: 1.5}),
      Plot.geo(countries, Plot.pointer(Plot.centroid({stroke: "currentColor", strokeWidth: 1.5}))),
      Plot.tip(countries, Plot.pointer(Plot.centroid({
        title: d => { const r = byIso.get(d.properties.iso3);
          if (!r) return `${d.properties.name ?? d.properties.iso3}\nnot scored (too little data)`;
          return `${r.name}\n${METRICS[metric]}: ${fmt(r[metric])}` + (rankKey ? ` (rank ${r[rankKey]} of ${scores.length})` : "")
            + `\nProspects ${fmt(r.FP)} · Survivability ${fmt(r.S)} · Flourishing ${fmt(r.F)}`; }
      })))
    ]
  });
  m.addEventListener("input", () => setFocus(m.value?.properties.iso3));
  display(m);
}
```

</div>

```js
const c = byIso.get(focus);
const band = (m) => `rank ${c[`${m}_rank`]} (90% band ${c[`${m}_rank_lo`].toFixed(0)}–${c[`${m}_rank_hi`].toFixed(0)})`;
```

## ${c.name}

<div class="grid grid-cols-3">
  <div class="card"><h2>Future Prospects</h2><span class="big">${fmt(c.FP)}</span><br><small>${band("FP")}</small></div>
  <div class="card"><h2>Survivability</h2><span class="big">${fmt(c.S)}</span><br><small>${band("S")}</small></div>
  <div class="card"><h2>Flourishing</h2><span class="big">${fmt(c.F)}</span><br><small>${band("F")}</small></div>
</div>

```js
const pillarRows = Object.entries(meta.pillars).map(([k, v]) => ({
  key: k, label: `${k} ${v.label}`, group: v.score === "S" ? "Survivability" : "Flourishing", value: c[k],
  imputed: (c.imputed_pillars ?? "").split(",").includes(k)
}));
const medians = Object.fromEntries(Object.keys(meta.pillars).map(k => [k, d3.median(scores, d => d[k])]));
```

<div class="card">

```js
resize(w => Plot.plot({
  title: `${c.name}: the ${pillarRows.length} pillars`,
  subtitle: "Bar = this country, tick = median of all scored countries",
  width: w, height: 490, marginLeft: 220, marginRight: 30, x: {domain: [0, 100], grid: true, label: "Score (0–100)"},
  y: {domain: pillarRows.map(d => d.label), label: null},
  marks: [
    Plot.barX(pillarRows, {y: "label", x: "value", fill: d => d.group === "Survivability" ? BLUES[3] : BLUES[2], rx: 2,
      tip: true, title: d => `${d.label}\n${fmt(d.value)} (median ${fmt(medians[d.key])})${d.imputed ? "\nno data, fully imputed" : ""}`}),
    Plot.tickX(pillarRows, {y: "label", x: d => medians[d.key], stroke: "currentColor", strokeWidth: 2}),
    Plot.text(pillarRows, {y: "label", x: "value", text: d => fmt(d.value), dx: 4, textAnchor: "start", fill: "currentColor"}),
    Plot.ruleX([0])
  ]
}))
```

</div>
<div class="grid grid-cols-2">
  <div class="card"><h2>S9 · Who backs ${c.name}</h2>${allyList(c.top_allies)}</div>
  <div class="card"><h2>S9 · Who pressures ${c.name}</h2>${allyList(c.top_rivals)}</div>
</div>

```js
function allyList(s) {
  if (!s) return html`<small>none of note</small>`;
  return html`<ol>${s.split("; ").map(t => { const i = t.lastIndexOf(" "); return html`<li>${t.slice(0, i)} <small>(${t.slice(i + 1)} of the total)</small></li>`; })}</ol>`;
}
```

<small>Share of the country's ally or rival total in S9, which weights each partner by its power, closeness and own prospects.</small>

<div class="card">

```js
resize(w => Plot.plot({
  title: "Survivability against Flourishing",
  subtitle: `Each dot is a country; ${c.name} is outlined. Top right = good prospects on both.`,
  width: w, height: Math.min(560, w * 0.6), grid: true,
  x: {domain: [0, 100], label: "Survivability →"}, y: {domain: [0, 100], label: "↑ Flourishing"},
  marks: [
    Plot.dot(scores, {x: "S", y: "F", r: 4, fill: BLUES[2], fillOpacity: 0.55,
      tip: true, title: d => `${d.name}\nS ${fmt(d.S)} · F ${fmt(d.F)} · Prospects ${fmt(d.FP)}`}),
    Plot.dot([c], {x: "S", y: "F", r: 7, stroke: "currentColor", strokeWidth: 2}),
    Plot.text([c], {x: "S", y: "F", text: "name", dy: -12, fill: "currentColor", fontWeight: "bold"})
  ]
}))
```

</div>

What lies behind each pillar for ${c.name}. Scores are 0–100 against fixed goalposts (2.5th to 97.5th percentile
of all countries since 2000), oriented so higher is always better. "Imputed" means the source had no recent value
and it was estimated from the country's other indicators.

```js
const indTable = indRows.filter(d => d.iso3 === focus).map(d => ({
  pillar: meta.indicators[d.indicator]?.pillar, indicator: meta.indicators[d.indicator]?.label,
  score: d.score, year: d.raw_year, imputed: d.imputed ? "yes" : "", source: meta.indicators[d.indicator]?.source
})).sort((a, b) => d3.descending(a.pillar[0], b.pillar[0]) || d3.ascending(a.pillar, b.pillar));
```

```js
Inputs.table(indTable, {rows: 14, columns: ["pillar", "indicator", "score", "year", "imputed", "source"],
  format: {score: v => v == null ? "n/a" : v.toFixed(0), year: v => v == null ? "" : String(v)},
  width: {indicator: 380, pillar: 50, score: 60, year: 60, imputed: 70}})
```

## Ranking

```js
const q = view(Inputs.search(scores, {placeholder: "Search countries…"}));
```

```js
Inputs.table(q, {
  columns: ["FP_rank", "name", "FP", "S", "F", "FP_rank_lo", "FP_rank_hi", "coverage"],
  header: {FP_rank: "Rank", name: "Country", FP: "Prospects", S: "Survivability", F: "Flourishing",
           FP_rank_lo: "Rank band from", FP_rank_hi: "to", coverage: "Data coverage"},
  format: {coverage: v => `${Math.round(v * 100)}%`, FP_rank_lo: v => v.toFixed(0), FP_rank_hi: v => v.toFixed(0)},
  sort: "FP_rank", rows: 20
})
```

## How well does it predict?

The index was rebuilt as it would have looked in ${meta.backtest.origins.join(", ")}, using only data available then,
and compared with what happened in the next ${meta.backtest.window_years} years
(${meta.backtest.n_country_origins} country-origins).

- **Survivability** separates countries that went on to suffer a catastrophic setback (armed violence above 1,000 deaths a year,
  a successful coup, inflation above 40%, a collapse of income or life expectancy) from those that did not with an AUC of
  **${meta.backtest.auc.S.toFixed(2)}**, against ${meta.backtest.auc.past_events.toFixed(2)} for "had such an event in the last 10 years"
  and ${meta.backtest.auc.log_gdp_pc.toFixed(2)} for GDP per capita. Adding S to those two baselines lifts the out-of-sample AUC from
  ${meta.backtest.out_of_sample["log_gdp+past_events"].auc.toFixed(2)} to **${meta.backtest.out_of_sample["log_gdp+past_events+S"].auc.toFixed(2)}**.
- **Flourishing** ranks countries' level 10 years later with a rank correlation of ${meta.backtest.flourishing.rho_F_vs_future_level.toFixed(2)}
  (today's level alone: ${meta.backtest.flourishing.rho_persistence_vs_future_level.toFixed(2)}), and it carries a modest extra signal about which
  countries will improve faster than their current level suggests (partial correlation ${meta.backtest.flourishing.partial_rho_F_vs_change.toFixed(2)}).

Not scored for lack of data: ${meta.not_scored.map(nameOf).join(", ")}.
Scores are derived from public sources (UN, World Bank, IMF, WHO, V-Dem, UCDP, ND-GAIN, WRI, FAO and others; full list in the method doc)
and are published under ${meta.licence}. As of ${meta.as_of}.

<style>
.big { font-size: 2.6rem; font-weight: 700; line-height: 1.1; }
</style>
