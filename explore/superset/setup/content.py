"""Create the DuckDB connection, a dataset, three charts and a dashboard through
Superset's REST API. Idempotent enough for a demo: re-running skips what exists."""
import json
import time

import requests

BASE = "http://localhost:8088"
s = requests.Session()
for _ in range(30):  # wait for the web server
    try:
        if s.get(f"{BASE}/health", timeout=2).ok:
            break
    except requests.ConnectionError:
        time.sleep(2)

tok = s.post(f"{BASE}/api/v1/security/login",
             json={"username": "admin", "password": "admin", "provider": "db", "refresh": True}).json()
s.headers["Authorization"] = f"Bearer {tok['access_token']}"
s.headers["X-CSRFToken"] = s.get(f"{BASE}/api/v1/security/csrf_token/").json()["result"]
s.headers["Referer"] = BASE


def find(kind, col, value):
    q = json.dumps({"filters": [{"col": col, "opr": "eq", "value": value}]})
    res = s.get(f"{BASE}/api/v1/{kind}/", params={"q": q}).json()["result"]
    return res[0]["id"] if res else None


def create(kind, body, col, value):
    found = find(kind, col, value)
    if found:
        print(f"{kind} '{value}' exists (id {found})")
        return found
    r = s.post(f"{BASE}/api/v1/{kind}/", json=body)
    if not r.ok:
        raise SystemExit(f"creating {kind} '{value}' failed: {r.status_code} {r.text}")
    print(f"created {kind} '{value}' (id {r.json()['id']})")
    return r.json()["id"]


db = create("database", {
    "database_name": "demographics",
    "sqlalchemy_uri": "duckdb:////data/explore.duckdb",
    "extra": json.dumps({"engine_params": {"connect_args": {"read_only": True}}}),
    "expose_in_sqllab": True,
}, "database_name", "demographics")

# A virtual (SQL) dataset: Superset's time-series charts want a real date column.
ds = create("dataset", {
    "database": db, "schema": "main", "table_name": "panel_by_year",
    "sql": "SELECT *, make_date(year, 1, 1) AS year_date FROM panel",
}, "table_name", "panel_by_year")


def metric(sql, label):
    return {"expressionType": "SQL", "sqlExpression": sql, "label": label}


def where(sql):
    return {"clause": "WHERE", "expressionType": "SQL", "sqlExpression": sql}


charts = {
    "Liberal democracy by income tercile": {
        "viz_type": "echarts_timeseries_line", "x_axis": "year_date", "time_grain_sqla": "P1Y",
        "metrics": [metric("AVG(libdem)", "Liberal democracy (avg)")], "groupby": ["income_group"],
        "adhoc_filters": [where("income_group IS NOT NULL")], "row_limit": 10000,
        "color_scheme": "supersetColors", "y_axis_bounds": [0, 0.8], "rich_tooltip": True,
    },
    "GDP per capita vs liberal democracy, 2024": {
        "viz_type": "bubble_v2", "entity": "name", "series": "income_group",
        "x": metric("MAX(gdp_pc_ppp)", "GDP per capita"), "y": metric("MAX(libdem)", "Liberal democracy"),
        "size": metric("MAX(population)", "Population"), "max_bubble_size": "25", "logXAxis": True,
        "adhoc_filters": [where("year = 2024 AND gdp_pc_ppp IS NOT NULL AND libdem IS NOT NULL")],
        "row_limit": 1000, "x_axis_label": "GDP per capita, PPP (log)", "y_axis_label": "Liberal democracy",
    },
    "Liberal democracy map, 2024": {
        "viz_type": "world_map", "entity": "iso3", "country_fieldtype": "cca3",
        "metric": metric("MAX(libdem)", "Liberal democracy"), "adhoc_filters": [where("year = 2024")],
        "row_limit": 1000, "linear_color_scheme": "schemeBlues", "show_bubbles": False,
    },
}
ids = []
for name, params in charts.items():
    ids.append(create("chart", {
        "slice_name": name, "viz_type": params["viz_type"], "datasource_id": ds,
        "datasource_type": "table", "params": json.dumps({**params, "datasource": f"{ds}__table"}),
    }, "slice_name", name))

# Dashboard: one row per chart.
pos = {"DASHBOARD_VERSION_KEY": "v2", "ROOT_ID": {"type": "ROOT", "id": "ROOT_ID", "children": ["GRID_ID"]},
       "GRID_ID": {"type": "GRID", "id": "GRID_ID", "children": [], "parents": ["ROOT_ID"]}}
for i, cid in enumerate(ids):
    row, ch = f"ROW-{i}", f"CHART-{i}"
    pos["GRID_ID"]["children"].append(row)
    pos[row] = {"type": "ROW", "id": row, "children": [ch], "parents": ["ROOT_ID", "GRID_ID"],
                "meta": {"background": "BACKGROUND_TRANSPARENT"}}
    pos[ch] = {"type": "CHART", "id": ch, "children": [], "parents": ["ROOT_ID", "GRID_ID", row],
               "meta": {"chartId": cid, "width": 12, "height": 60}}
dash = create("dashboard", {"dashboard_title": "GDP vs democracy", "published": True,
                            "position_json": json.dumps(pos)}, "dashboard_title", "GDP vs democracy")
for cid in ids:
    s.put(f"{BASE}/api/v1/chart/{cid}", json={"dashboards": [dash]}).raise_for_status()
print(f"open {BASE}/superset/dashboard/{dash}/  (admin / admin)")
