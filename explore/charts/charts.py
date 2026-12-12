"""Altair and Plotly versions of the same three charts, written to explore/charts/out/*.html.

    1. line:        average liberal democracy per income tercile, 1990-2025
    2. scatter:     GDP per capita (log) vs liberal democracy, one dot per country, with a year slider
    3. choropleth:  liberal democracy on a world map, with a year slider (Plotly only; Altair
                    needs a separate TopoJSON keyed on ISO3, so it is left out)

Run from anywhere:  explore/.venv/bin/python explore/charts/charts.py
"""
from pathlib import Path

import altair as alt
import duckdb
import plotly.express as px

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)

con = duckdb.connect(str(ROOT / "data/explore.duckdb"), read_only=True)
panel = con.sql("SELECT * FROM panel WHERE libdem IS NOT NULL").pl()
lines = con.sql("""
    SELECT year, income_group, avg(libdem) AS libdem, count(*) AS countries
    FROM panel WHERE income_group IS NOT NULL AND libdem IS NOT NULL
    GROUP BY ALL ORDER BY year""").pl()
scatter = (panel.drop_nulls(["gdp_pc_ppp", "population"])
           .sort("population", descending=True).to_pandas())  # big bubbles drawn first, small ones on top

GROUPS = ["Low", "Middle", "High"]
COLORS = ["#257de0", "#f47230", "#00b894"]      # categorical slots 1-3 (validated all-pairs)
DOT = "#257de0"
BLUES = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]  # sequential, light = low
LIBDEM = "Liberal democracy index (V-Dem, 0-1)"
GDP = "GDP per capita, PPP (constant 2021 $, log scale)"

# --------------------------------------------------------------------- Altair
alt.data_transformers.disable_max_rows()
base_cfg = dict(font="system-ui, sans-serif")

line = (alt.Chart(lines.to_pandas(), title="Richer countries score higher; all three groups have slipped since the mid-2010s")
        .mark_line(strokeWidth=2)
        .encode(x=alt.X("year:O", title=None, axis=alt.Axis(values=list(range(1990, 2026, 5)), labelAngle=0)),
                y=alt.Y("libdem:Q", title=LIBDEM, scale=alt.Scale(domain=[0, 0.8])),
                color=alt.Color("income_group:N", title="Income tercile", sort=GROUPS,
                                scale=alt.Scale(domain=GROUPS, range=COLORS)),
                tooltip=["year", "income_group", alt.Tooltip("libdem:Q", format=".3f"), "countries"]))
line = (line + line.mark_point(size=60, filled=True, opacity=0)          # invisible, larger hover targets
        ).properties(width=640, height=320).configure(**base_cfg).configure_axis(grid=True, gridColor="#eee")
line.save(OUT / "altair_line.html")

year = alt.param(name="year", value=2024, bind=alt.binding_range(min=1990, max=2025, step=1, name="Year "))
pts = (alt.Chart(scatter, title="GDP per capita vs liberal democracy")
       .mark_circle(color=DOT, opacity=0.7, stroke="white", strokeWidth=1)
       .encode(x=alt.X("gdp_pc_ppp:Q", title=GDP, scale=alt.Scale(type="log", domain=[500, 200000])),
               y=alt.Y("libdem:Q", title=LIBDEM, scale=alt.Scale(domain=[0, 1])),
               size=alt.Size("population:Q", title="Population", scale=alt.Scale(range=[20, 1500]), legend=None),
               tooltip=["name", "year", alt.Tooltip("gdp_pc_ppp:Q", format=",.0f"),
                        alt.Tooltip("libdem:Q", format=".2f"), "regime"])
       .add_params(year).transform_filter(alt.datum.year == year)
       .properties(width=640, height=420).configure(**base_cfg))
pts.save(OUT / "altair_scatter.html")

# --------------------------------------------------------------------- Plotly
layout = dict(template="plotly_white", font_family="system-ui, sans-serif")

fig = px.line(lines.to_pandas(), x="year", y="libdem", color="income_group",
              category_orders={"income_group": GROUPS}, color_discrete_sequence=COLORS,
              labels={"libdem": LIBDEM, "year": "", "income_group": "Income tercile"},
              title="Richer countries score higher; all three groups have slipped since the mid-2010s")
fig.update_traces(line_width=2).update_layout(hovermode="x unified", yaxis_range=[0, 0.8], **layout)
fig.write_html(OUT / "plotly_line.html", include_plotlyjs="cdn")

fig = px.scatter(scatter.sort_values("year", kind="stable"), x="gdp_pc_ppp", y="libdem", size="population", size_max=45,
                 animation_frame="year", hover_name="name", log_x=True, range_x=[500, 200000], range_y=[0, 1],
                 hover_data={"regime": True, "population": ":,.0f", "gdp_pc_ppp": ":,.0f", "year": False},
                 color_discrete_sequence=[DOT], labels={"gdp_pc_ppp": GDP, "libdem": LIBDEM},
                 title="GDP per capita vs liberal democracy (press play)")
fig.update_traces(marker=dict(line=dict(width=1, color="white"), opacity=0.7)).update_layout(**layout)
fig.write_html(OUT / "plotly_scatter.html", include_plotlyjs="cdn", auto_play=False)

fig = px.choropleth(panel.sort("year").to_pandas(), locations="iso3", color="libdem", hover_name="name",
                    animation_frame="year", range_color=[0, 1], color_continuous_scale=BLUES,
                    hover_data={"iso3": False, "year": False, "regime": True, "libdem": ":.2f"},
                    labels={"libdem": "Liberal<br>democracy"}, title="Liberal democracy index (V-Dem)")
fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth")
fig.update_layout(margin=dict(l=0, r=0, t=50, b=0), **layout)
fig.layout.sliders[0].active = len(fig.frames) - 1                 # open on the latest year
fig.update(data=fig.frames[-1].data)
fig.write_html(OUT / "plotly_choropleth.html", include_plotlyjs="cdn", auto_play=False)

for p in sorted(OUT.glob("*.html")):
    print(f"wrote {p.relative_to(ROOT)}  ({p.stat().st_size / 1e3:.0f} KB)")
