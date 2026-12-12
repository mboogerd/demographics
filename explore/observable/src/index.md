---
title: GDP per capita vs democracy
sql:
  panel: ./data/panel.parquet
---

# GDP per capita vs democracy

Observable Framework builds a static site. The Parquet file comes from a *data loader*
(`src/data/panel.parquet.sh`) at build time; in the browser it is queried with
DuckDB-WASM through `sql` code blocks and drawn with Observable Plot.

```sql id=trend
SELECT year, income_group, avg(libdem) AS libdem, count(*)::INT AS countries
FROM panel
WHERE income_group IS NOT NULL AND libdem IS NOT NULL
GROUP BY ALL ORDER BY year
```

```js
const groups = ["Low", "Middle", "High"];
const colors = ["#257de0", "#f47230", "#00b894"];
```

<div class="card">

```js
Plot.plot({
  title: "Average liberal democracy score by income tercile",
  width, height: 320,
  y: {domain: [0, 0.8], grid: true, label: "Liberal democracy (V-Dem, 0-1)"},
  x: {tickFormat: "d", label: null},
  color: {domain: groups, range: colors, legend: true},
  marks: [
    Plot.ruleY([0]),
    Plot.lineY(trend, {x: "year", y: "libdem", stroke: "income_group", strokeWidth: 2, tip: true}),
    Plot.text(trend, Plot.selectLast({x: "year", y: "libdem", z: "income_group", text: "income_group", dx: 6, textAnchor: "start"}))
  ]
})
```

</div>

```js
const year = view(Inputs.range([1990, 2025], {step: 1, value: 2024, label: "Year"}));
```

```js
// A parameterised query: ${year} becomes a bound parameter.
const points = sql`SELECT name, regime, gdp_pc_ppp, libdem, population
                   FROM panel
                   WHERE year = ${year} AND gdp_pc_ppp IS NOT NULL AND libdem IS NOT NULL
                   ORDER BY population DESC`;
```

<div class="card">

```js
Plot.plot({
  title: `GDP per capita vs liberal democracy, ${year}`,
  width, height: 440,
  x: {type: "log", domain: [500, 200000], grid: true, label: "GDP per capita, PPP (constant 2021 $)"},
  y: {domain: [0, 1], grid: true, label: "Liberal democracy (V-Dem)"},
  r: {range: [2, 30]},
  marks: [
    Plot.dot(points, {x: "gdp_pc_ppp", y: "libdem", r: "population", fill: "#257de0", fillOpacity: 0.7,
                      stroke: "white", channels: {name: "name", regime: "regime"}, tip: true})
  ]
})
```

</div>

```js
Inputs.table(points, {columns: ["name", "regime", "gdp_pc_ppp", "libdem", "population"],
                      format: {gdp_pc_ppp: d => Math.round(d).toLocaleString()}})
```
