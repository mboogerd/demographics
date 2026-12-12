---
title: GDP per capita vs democracy
---

Evidence turns Markdown with SQL blocks into a static site. `npm run sources` pulls
`sources/demographics/panel.sql` out of `data/explore.duckdb`; the queries below run on that
extract in the browser.

```sql trend
select year, income_group, avg(libdem) as libdem, count(*) as countries
from demographics.panel
where income_group is not null and libdem is not null
group by year, income_group
order by year, case income_group when 'Low' then 1 when 'Middle' then 2 else 3 end
```

<LineChart
  data={trend}
  x=year
  y=libdem
  series=income_group
  title="Average liberal democracy score by income tercile"
  yAxisTitle="Liberal democracy (V-Dem, 0-1)"
  yMax=0.8
  xFmt="0"
/>

<Slider title="Year" name="year" min=1990 max=2025 step=1 defaultValue=2024 fmt=id />

```sql points
select name, regime, gdp_pc_ppp, libdem, population
from demographics.panel
where year = ${inputs.year}
  and gdp_pc_ppp is not null and libdem is not null
order by population desc
```

<BubbleChart
  data={points}
  x=gdp_pc_ppp
  y=libdem
  size=population
  xLog=true
  xMin=500
  xMax=200000
  yMin=0
  yMax=1
  tooltipTitle=name
  title="GDP per capita vs liberal democracy, {inputs.year}"
  xAxisTitle="GDP per capita, PPP (constant 2021 $, log)"
  yAxisTitle="Liberal democracy (V-Dem)"
/>

```sql latest
select iso3, name, libdem from demographics.panel where year = ${inputs.year} and libdem is not null
```

<AreaMap
  data={latest}
  areaCol=iso3
  geoJsonUrl="https://cdn.jsdelivr.net/gh/nvkelso/natural-earth-vector@master/geojson/ne_110m_admin_0_countries.geojson"
  geoId=ISO_A3_EH
  value=libdem
  valueFmt="0.00"
  min=0
  max=1
  title="Liberal democracy, {inputs.year}"
/>

<DataTable data={points} search=true rows=10>
  <Column id=name />
  <Column id=regime />
  <Column id=gdp_pc_ppp fmt="#,##0" title="GDP per capita" />
  <Column id=libdem fmt="0.00" contentType=colorscale />
</DataTable>
