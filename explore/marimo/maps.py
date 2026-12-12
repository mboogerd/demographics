import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import json
    from pathlib import Path

    import altair as alt
    import duckdb
    import marimo as mo
    import polars as pl

    ROOT = Path(__file__).resolve().parents[2]
    DERIVED = ROOT / "data/derived"
    # world-atlas 110m TopoJSON with an iso3 property added (see explore/shared/).
    world = alt.InlineData(
        values=json.loads((ROOT / "explore/shared/countries-110m.json").read_text()),
        format=alt.DataFormat(type="topojson", feature="countries"),
    )
    metrics = pl.read_parquet(DERIVED / "relations_metrics.parquet")
    pairs = pl.read_parquet(DERIVED / "relations_pairs.parquet")
    info = json.loads((DERIVED / "relations_metrics_meta.json").read_text())
    con = duckdb.connect(str(ROOT / "data/explore.duckdb"), read_only=True)
    return alt, con, info, metrics, mo, pairs, pl, world


@app.cell
def _(alt):
    # Colours: diverging red <-> grey <-> blue (hostile .. neutral .. robust), sequential blues.
    RED, MID, BLUE = "#ec4647", "#efefef", "#257de0"
    BLUES = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
    WARM = ["#fde3d6", "#f7a77f", "#f47230", "#c94f12", "#8a3209"]

    def color_scale(spec):
        """Turn a metric's scale/domain from build.py into an Altair colour scale."""
        kind, dom = spec["scale"], spec["domain"]
        if kind == "diverging":
            return alt.Scale(domain=dom, range=[RED, MID, BLUE], clamp=True)
        if kind.startswith("sequential-log"):
            return alt.Scale(type="log", domain=[dom[0], dom[-1]], range=WARM if kind.endswith("warm") else BLUES, clamp=True)
        return alt.Scale(domain=dom, range=BLUES, clamp=True)

    RELATION = alt.Scale(domain=[0.3, 0.5, 0.7], range=[RED, MID, BLUE], clamp=True)
    return BLUES, RELATION, color_scale


@app.cell
def _(mo):
    mo.md("""
    # Maps in marimo

    **Country relations** (survey run *jev-v1*): pick a metric for the overview map, then
    **click a country** to see how it rates every other country, and how they rate it.
    Below that, liberal democracy by year.
    """)
    return


@app.cell
def _(info, mo):
    metric = mo.ui.dropdown({m["label"]: k for k, m in info["metrics"].items()},
                            value="How others see it", label="Overview metric")
    metric
    return (metric,)


@app.cell
def _(alt, color_scale, info, metric, metrics, mo, world):
    spec = info["metrics"][metric.value]
    pick = alt.selection_point(fields=["iso3"], name="pick")
    overview = mo.ui.altair_chart(
        alt.Chart(metrics.to_pandas(), title=f"{spec['label']} ({spec['unit']})")
        .mark_geoshape(stroke="white", strokeWidth=0.5, cursor="pointer")
        .transform_lookup(lookup="iso3", from_=alt.LookupData(world, key="properties.iso3"), as_="geo")
        .encode(shape="geo:G",
                color=alt.Color(f"{metric.value}:Q", scale=color_scale(spec), legend=alt.Legend(orient="bottom", title=None)),
                opacity=alt.condition(pick, alt.value(1), alt.value(0.35)),
                tooltip=["name:N", alt.Tooltip(f"{metric.value}:Q", format=".2f")])
        .add_params(pick)
        .project("equalEarth")
        .properties(width=760, height=380),
        legend_selection=False,
    )
    mo.vstack([overview, mo.md(f"<small>{spec['desc']}</small>")])
    return (overview,)


@app.cell
def _(metrics, overview):
    # The clicked country (first one if several are shift-clicked); Netherlands until you click.
    _sel = overview.value
    focus = list(_sel["iso3"])[0] if len(_sel) and len(_sel) < len(metrics) else "NLD"
    focus_name = metrics.filter(iso3=focus)["name"][0]
    return focus, focus_name


@app.cell
def _(RELATION, alt, focus, focus_name, mo, pairs, pl, world):
    def relation_map(df, iso_col, title):
        return (
            alt.Chart(df.to_pandas(), title=title)
            .mark_geoshape(stroke="white", strokeWidth=0.5)
            .transform_lookup(lookup=iso_col, from_=alt.LookupData(world, key="properties.iso3"), as_="geo")
            .encode(shape="geo:G",
                    color=alt.Color("robustness:Q", scale=RELATION, legend=alt.Legend(orient="bottom", title="Robustness")),
                    tooltip=[alt.Tooltip("rater_name:N", title="Rater"), alt.Tooltip("target_name:N", title="About"),
                             alt.Tooltip("robustness:Q", format=".2f"), alt.Tooltip("friendliness:Q", format=".2f"),
                             alt.Tooltip("dependability:Q", format=".2f"), alt.Tooltip("confidence:Q", format=".2f")])
            .project("equalEarth")
            .properties(width=370, height=210)
        )

    sees = pairs.filter(pl.col("rater") == focus)
    seen = pairs.filter(pl.col("target") == focus)
    mo.vstack([
        mo.md(f"## {focus_name}"),
        mo.hstack([relation_map(sees, "target", f"How {focus_name} sees others"),
                   relation_map(seen, "rater", f"How others see {focus_name}")], widths="equal"),
    ])
    return seen, sees


@app.cell
def _(focus_name, mo, pl, seen, sees):
    both = (sees.select(iso3="target", country="target_name", it_gives="robustness")
            .join(seen.select(iso3="rater", they_give="robustness"), on="iso3")
            .with_columns(gap=(pl.col("they_give") - pl.col("it_gives")).round(2)))
    mo.ui.tabs({
        "Closest": mo.ui.table(both.sort("it_gives", descending=True).head(15), selection=None),
        "Most hostile": mo.ui.table(both.sort("it_gives").head(15), selection=None),
        f"Biggest gaps (others vs {focus_name})": mo.ui.table(both.sort(pl.col("gap").abs(), descending=True).head(15), selection=None),
    })
    return


@app.cell
def _(mo):
    mo.md("""
    ## Liberal democracy over time
    """)
    return


@app.cell
def _(mo):
    year = mo.ui.slider(1990, 2025, value=2024, label="Year (shown in the map title)", full_width=True)
    year
    return (year,)


@app.cell
def _(BLUES, alt, con, world, year):
    demo = con.sql(f"SELECT iso3, name, libdem, regime FROM panel WHERE year = {year.value} AND libdem IS NOT NULL").pl()
    (
        alt.Chart(demo.to_pandas(), title=f"Liberal democracy index (V-Dem), {year.value}")
        .mark_geoshape(stroke="white", strokeWidth=0.5)
        .transform_lookup(lookup="iso3", from_=alt.LookupData(world, key="properties.iso3"), as_="geo")
        .encode(shape="geo:G",
                color=alt.Color("libdem:Q", scale=alt.Scale(domain=[0, 1], range=BLUES), legend=alt.Legend(orient="bottom", title=None)),
                tooltip=["name:N", alt.Tooltip("libdem:Q", format=".2f"), "regime:N"])
        .project("equalEarth")
        .properties(width=760, height=380)
    )
    return


if __name__ == "__main__":
    app.run()
