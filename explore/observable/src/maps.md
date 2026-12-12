---
title: Maps
sql:
  pairs: ./data/relations_pairs.parquet
  panel: ./data/panel.parquet
---

# Maps in Observable Framework

**Country relations** (survey run *jev-v1*). Pick a metric for the overview map. **Hover** a
country to preview it, **click** to lock it; the two maps below show how that country rates
everyone else and how everyone else rates it.

```js
const world = await FileAttachment("data/countries-110m.json").json();
const countries = topojson.feature(world, world.objects.countries);
const metrics = (await FileAttachment("data/relations_metrics.parquet").parquet()).toArray().map(d => d.toJSON());
const info = await FileAttachment("data/relations_metrics_meta.json").json();
const byIso = new Map(metrics.map(d => [d.iso3, d]));
const nameOf = iso => byIso.get(iso)?.name ?? iso;

// Colours: hostile red <-> neutral grey <-> robust blue; sequential blues; warm for adversaries.
const RED = "#ec4647", MID = "#efefef", BLUE = "#257de0";
const BLUES = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"];
const WARM = ["#fde3d6", "#f7a77f", "#f47230", "#c94f12", "#8a3209"];
function colorScale({scale, domain}) {
  if (scale === "diverging") return {type: "linear", domain, range: [RED, MID, BLUE], clamp: true};
  if (scale.startsWith("sequential-log"))
    return {type: "log", domain: [domain[0], domain.at(-1)], range: scale.endsWith("warm") ? WARM : BLUES, interpolate: "rgb", clamp: true};
  return {type: "linear", domain, range: BLUES, clamp: true};
}
const RELATION = {type: "linear", domain: [0.3, 0.5, 0.7], range: [RED, MID, BLUE], clamp: true, legend: true, label: "Robustness"};
```

```js
const metric = view(Inputs.select(Object.keys(info.metrics), {
  label: "Overview metric", value: "inbound", format: k => info.metrics[k].label
}));
```

```js
// The locked or hovered country. Starts on the Netherlands.
const focus = Mutable("NLD");
const setFocus = iso => focus.value = iso;
```

<div class="card">

```js
{
  const spec = info.metrics[metric];
  const overview = Plot.plot({
    title: `${spec.label} (${spec.unit})`,
    subtitle: spec.desc,
    width, height: width * 0.48,
    projection: "equal-earth",
    color: {...colorScale(spec), legend: true},
    marks: [
      Plot.geo(countries, {fill: d => byIso.get(d.properties.iso3)?.[metric] ?? null, stroke: "white", strokeWidth: 0.5}),
      Plot.geo(countries, Plot.pointer(Plot.centroid({stroke: "currentColor", strokeWidth: 1.5}))),
      Plot.tip(countries, Plot.pointer(Plot.centroid({
        title: d => `${nameOf(d.properties.iso3)}\n${spec.label}: ${byIso.get(d.properties.iso3)?.[metric]?.toFixed(2) ?? "no data"}`
      })))
    ]
  });
  overview.addEventListener("input", () => { if (overview.value?.properties.iso3) setFocus(overview.value.properties.iso3); });
  display(overview);
}
```

</div>

```js
const sees = sql`SELECT target AS iso3, target_name AS name, robustness, friendliness, dependability, confidence
                 FROM pairs WHERE rater = ${focus}`;
const seen = sql`SELECT rater AS iso3, rater_name AS name, robustness, friendliness, dependability, confidence
                 FROM pairs WHERE target = ${focus}`;
```

```js
function relationMap(rows, title, w) {
  const by = new Map(Array.from(rows, d => [d.iso3, d]));
  return Plot.plot({
    title, width: w, height: w * 0.5, projection: "equal-earth", color: RELATION,
    marks: [
      Plot.geo(countries, {fill: d => by.get(d.properties.iso3)?.robustness ?? null, stroke: "white", strokeWidth: 0.5}),
      // The focus country itself: solid in the text colour, so it shows in light and dark themes.
      Plot.geo(countries.features.filter(d => d.properties.iso3 === focus), {fill: "currentColor"}),
      Plot.tip(countries, Plot.pointer(Plot.centroid({
        title: d => { const r = by.get(d.properties.iso3);
          return r ? `${r.name}\nrobustness ${r.robustness.toFixed(2)}\nfriendliness ${r.friendliness.toFixed(2)}\ndependability ${r.dependability.toFixed(2)}` : nameOf(d.properties.iso3); }
      })))
    ]
  });
}
```

## ${nameOf(focus)}

<div class="grid grid-cols-2">
  <div class="card">${resize(w => relationMap(sees, `How ${nameOf(focus)} sees others`, w))}</div>
  <div class="card">${resize(w => relationMap(seen, `How others see ${nameOf(focus)}`, w))}</div>
</div>

```js
const both = sql`SELECT s.name AS country, s.robustness AS it_gives, o.robustness AS they_give,
                        round(o.robustness - s.robustness, 2) AS gap
                 FROM (SELECT target AS iso3, target_name AS name, robustness FROM pairs WHERE rater = ${focus}) s
                 JOIN (SELECT rater AS iso3, robustness FROM pairs WHERE target = ${focus}) o USING (iso3)
                 ORDER BY abs(o.robustness - s.robustness) DESC`;
```

Biggest gaps between how ${nameOf(focus)} rates a country and how that country rates it back:

```js
// Keep the SQL order (largest |gap| first); click a column header to re-sort.
Inputs.table(both, {rows: 12})
```

## Liberal democracy over time

```js
const year = view(Inputs.range([1990, 2025], {step: 1, value: 2024, label: "Year"}));
```

```js
const demo = sql`SELECT iso3, name, libdem, regime FROM panel WHERE year = ${year} AND libdem IS NOT NULL`;
```

<div class="card">

```js
{
  const by = new Map(Array.from(demo, d => [d.iso3, d]));
  display(Plot.plot({
    title: `Liberal democracy index (V-Dem), ${year}`,
    width, height: width * 0.48, projection: "equal-earth",
    color: {type: "linear", domain: [0, 1], range: BLUES, legend: true},
    marks: [
      Plot.geo(countries, {fill: d => by.get(d.properties.iso3)?.libdem ?? null, stroke: "white", strokeWidth: 0.5}),
      Plot.tip(countries, Plot.pointer(Plot.centroid({
        title: d => { const r = by.get(d.properties.iso3);
          return r ? `${r.name}\n${r.libdem.toFixed(2)} (${r.regime})` : d.properties.name; }
      })))
    ]
  }));
}
```

</div>
