import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    from pathlib import Path

    import altair as alt
    import duckdb
    import marimo as mo
    import polars as pl

    ROOT = Path(__file__).resolve().parents[2]
    con = duckdb.connect(str(ROOT / "data/explore.duckdb"), read_only=True)
    return alt, con, mo, pl


@app.cell
def _(mo):
    mo.md("""
    # GDP per capita vs democracy

    marimo is a reactive notebook: move a control and every cell that depends on it re-runs.
    The notebook is a plain `.py` file, so it diffs cleanly in git and runs as a script or app.
    """)
    return


@app.cell
def _(con, mo):
    continents = [r[0] for r in con.sql("SELECT DISTINCT continent FROM panel ORDER BY 1").fetchall()]
    year = mo.ui.slider(1990, 2025, value=2024, label="Year", show_value=True)
    continent = mo.ui.multiselect(continents, value=continents, label="Continents")
    mo.hstack([year, continent], justify="start", gap=2)
    return continent, year


@app.cell
def _(con, continent, mo, year):
    # A SQL cell: marimo runs it on DuckDB and hands back a Polars DataFrame (`df`).
    # Python values ({year.value}) are interpolated into the query.
    df = mo.sql(
        f"""
        SELECT name, continent, round(gdp_pc_ppp) AS gdp_pc_ppp, libdem, population, regime
        FROM panel
        WHERE year = {year.value}
          AND continent IN ({", ".join(f"'{c}'" for c in continent.value) or "''"})
          AND gdp_pc_ppp IS NOT NULL AND libdem IS NOT NULL
        """,
        engine=con,
    )
    return (df,)


@app.cell
def _(alt, df, mo, year):
    # Brush over the chart to select countries; the selection flows into the next cell.
    chart = mo.ui.altair_chart(
        alt.Chart(df.sort("population", descending=True).to_pandas(), title=f"{year.value}: drag to select countries")
        .mark_circle(color="#257de0", opacity=0.7, stroke="white", strokeWidth=1)
        .encode(
            x=alt.X("gdp_pc_ppp:Q", title="GDP per capita, PPP (log)", scale=alt.Scale(type="log", domain=[500, 200000])),
            y=alt.Y("libdem:Q", title="Liberal democracy (V-Dem)", scale=alt.Scale(domain=[0, 1])),
            size=alt.Size("population:Q", scale=alt.Scale(range=[20, 1200]), legend=None),
            tooltip=["name", alt.Tooltip("gdp_pc_ppp:Q", format=",.0f"), alt.Tooltip("libdem:Q", format=".2f"), "regime"],
        )
        .properties(width=620, height=380)
    )
    chart
    return (chart,)


@app.cell
def _(chart, df, mo):
    picked = chart.value if len(chart.value) else df
    mo.vstack([mo.md(f"**{len(picked)} countries** (all shown when nothing is selected)"),
               mo.ui.table(picked, page_size=8)])
    return


@app.cell
def _(mo):
    mo.md("""
    ## The same question over time, in Polars
    """)
    return


@app.cell
def _(con, pl):
    trend = (
        con.sql("SELECT year, income_group, libdem FROM panel").pl()
        .drop_nulls()
        .group_by("year", "income_group")
        .agg(pl.col("libdem").mean().round(3))
        .pivot(on="income_group", index="year", values="libdem")
        .select("year", "Low", "Middle", "High")
        .sort("year")
    )
    trend
    return


if __name__ == "__main__":
    app.run()
