"""Custom downloaders for API-based sources (method: api in sources.yaml).

Each handler has the signature handler(src, dest, args, download, session, root)
and returns a list of file-info dicts (see fetch.download), raising
fetch.FetchError on failure.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from fetch import FetchError, sha256


def _save_json(obj, path: Path, root: Path, url: str) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))
    return {"url": url, "file": str(path.relative_to(root)), "bytes": path.stat().st_size, "sha256": sha256(path)}


def _get_json(session, url, params=None, tries=3):
    last = None
    for i in range(tries):
        try:
            r = session.get(url, params=params, timeout=120, headers={"Accept": "application/json"})
            if r.status_code == 200:
                return r.json()
            last = f"HTTP {r.status_code}"
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(3 * (i + 1))
                continue
            break
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"
            time.sleep(3 * (i + 1))
    raise FetchError(f"{url}: {last}")


def imf_datamapper(src, dest, args, download, session, root):
    """IMF DataMapper API: one JSON per indicator (WEO, Fiscal Monitor, Global Debt Database series)."""
    base = "https://www.imf.org/external/datamapper/api/v1"
    files, errors = [], []
    # Full indicator catalogue for reference
    try:
        files.append(_save_json(_get_json(session, f"{base}/indicators"), dest / "indicators.json", root, f"{base}/indicators"))
    except FetchError as e:
        errors.append(str(e))
    for ind in src["indicators"]:
        url = f"{base}/{ind}"
        try:
            files.append(_save_json(_get_json(session, url), dest / f"{ind}.json", root, url))
        except FetchError as e:
            errors.append(str(e))
        time.sleep(0.5)
    if not files or len(errors) == len(src["indicators"]):
        raise FetchError(" | ".join(errors))
    if errors:
        files.append({"partial_errors": errors})
    return files


def who_gho(src, dest, args, download, session, root):
    """WHO Global Health Observatory OData API: one JSON per indicator code."""
    base = "https://ghoapi.azureedge.net/api"
    files, errors = [], []
    for code in src["indicators"]:
        url = f"{base}/{code}"
        try:
            files.append(_save_json(_get_json(session, url), dest / f"{code}.json", root, url))
        except FetchError as e:
            errors.append(str(e))
    if not files:
        raise FetchError(" | ".join(errors))
    if errors:
        files.append({"partial_errors": errors})
    return files


def unhcr(src, dest, args, download, session, root):
    """UNHCR Refugee Data Finder API: population figures by country of origin and asylum, all years."""
    base = "https://api.unhcr.org/population/v1/population/"
    rows, page = [], 1
    while True:
        js = _get_json(session, base, params={"limit": 10000, "page": page, "yearFrom": 1951, "yearTo": 2100,
                                              "coo_all": "true", "coa_all": "true"})
        items = js.get("items", [])
        rows.extend(items)
        if page >= int(js.get("maxPages", 1)) or not items:
            break
        page += 1
    return [_save_json(rows, dest / "unhcr_population_coo_coa.json", root, base)]


def views(src, dest, args, download, session, root):
    """ViEWS conflict forecasts API: latest country-month (cm) forecasts."""
    base = "https://api.viewsforecasting.org"
    runs = _get_json(session, base)
    files = [_save_json(runs, dest / "runs.json", root, base)]
    run_names = runs.get("runs") if isinstance(runs, dict) else runs
    if not run_names:
        raise FetchError("no runs listed at api.viewsforecasting.org")
    # Forecast runs are named like fatalities003_2026_10_t01; pick the newest by (year, month, model).
    import re
    fat = [r for r in run_names if re.fullmatch(r"fatalities\d+_\d{4}_\d{2}_t\d+", r)]
    if not fat:
        raise FetchError("no fatalities*_YYYY_MM_t* runs listed at api.viewsforecasting.org")
    latest = max(fat, key=lambda r: (r.split("_")[1], r.split("_")[2], r))
    url = f"{base}/{latest}/cm"
    rows, next_url = [], url
    while next_url:
        js = _get_json(session, next_url)
        rows.extend(js.get("data", []))
        next_url = js.get("next_page") or None
    files.append(_save_json(rows, dest / f"{latest}_cm.json", root, url))
    files.append({"version": latest})
    return files


def openalex(src, dest, args, download, session, root):
    """OpenAlex: count of works per country per publication year (group_by)."""
    base = "https://api.openalex.org/works"
    out = {}
    for year in range(src.get("year_from", 1990), src.get("year_to", 2025) + 1):
        js = _get_json(session, base, params={"filter": f"publication_year:{year}",
                                              "group_by": "authorships.countries", "per-page": 200})
        out[year] = js.get("group_by", [])
        time.sleep(0.2)
    return [_save_json(out, dest / "openalex_works_by_country_year.json", root, base)]


def climatewatch(src, dest, args, download, session, root):
    """Climate Watch historical emissions (CAIT / PIK / UNFCCC) via its public API."""
    base = "https://www.climatewatchdata.org/api/v1/data/historical_emissions"
    rows, page = [], 1
    while True:
        js = _get_json(session, base, params={"page": page, "per_page": 500, "source_ids[]": src.get("source_id", "")})
        data = js.get("data", [])
        rows.extend(data)
        if len(data) < 500:
            break
        page += 1
        if page > 400:
            break
    if not rows:
        raise FetchError(f"{base}: no rows")
    return [_save_json(rows, dest / "historical_emissions.json", root, base)]


def unido_cip(src, dest, args, download, session, root):
    """UNIDO Competitive Industrial Performance via the stat.unido.org portal API (one POST per year)."""
    base = "https://stat.unido.org/portal/dataset"
    meta = _get_json(session, f"{base}/getDataset/CIP")
    files = [_save_json(meta, dest / "cip_dataset_meta.json", root, f"{base}/getDataset/CIP")]
    periods = meta.get("periods") or list(range(src.get("year_from", 1990), src.get("year_to", 2024) + 1))
    years = sorted({int(str(p)[:4]) for p in periods})
    out, errors = {}, []
    for y in years:
        url = f"{base}/getCipData"
        try:
            r = session.post(url, json={"year": str(y), "fullPrecision": True}, timeout=120,
                             headers={"Accept": "application/json"})
            if r.status_code != 200:
                raise FetchError(f"{url} year {y}: HTTP {r.status_code}")
            out[y] = r.json()
        except (FetchError, ValueError) as e:
            errors.append(str(e))
        time.sleep(0.3)
    if not out:
        raise FetchError(" | ".join(errors) or "no CIP data")
    files.append(_save_json(out, dest / "cip_by_year.json", root, f"{base}/getCipData"))
    files.append({"version": f"CIP release {meta.get('production_year')}, years {min(out)}-{max(out)}"})
    if errors:
        files.append({"partial_errors": errors})
    return files


def aquastat(src, dest, args, download, session, root):
    """FAO AQUASTAT via the FAO data-catalog BigQuery CSV export, one request per year (server caps at 50k rows)."""
    base = "https://api.data.apps.fao.org/api/v2/bigquery"
    sql = ("https://data.apps.fao.org/catalog/dataset/945666e6-7803-4621-b8ef-cfd885a84596/resource/"
           "4a000a1b-24f0-4328-aab6-b9b525892090/download/query_en.sql")
    out = dest / "aquastat_all_years.csv"
    dest.mkdir(parents=True, exist_ok=True)
    header, rows_total, years_ok, errors = None, 0, [], []
    with open(out, "w", encoding="utf-8", newline="") as fh:
        for y in range(src.get("year_from", 1958), src.get("year_to", 2026) + 1):
            params = {"sql_url": sql, "area": "World", "type": "all", "variable": "100,101,102,103,104", "year": y}
            try:
                r = session.get(base, params=params, timeout=300)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{y}: {e}")
                continue
            if r.status_code != 200:
                errors.append(f"{y}: HTTP {r.status_code}")
                continue
            lines = r.content.decode("utf-8-sig").splitlines()
            if len(lines) <= 1:
                continue
            if len(lines) - 1 >= 50000:
                raise FetchError(f"year {y} hit the 50,000-row cap; split the request further")
            if header is None:
                header = lines[0]
                fh.write(header + "\n")
            fh.write("\n".join(lines[1:]) + "\n")
            rows_total += len(lines) - 1
            years_ok.append(y)
    if not years_ok:
        raise FetchError("no AQUASTAT rows: " + " | ".join(errors[:5]))
    files = [{"url": base, "file": str(out.relative_to(root)), "bytes": out.stat().st_size, "sha256": sha256(out),
              "rows": rows_total}, {"version": f"years {min(years_ok)}-{max(years_ok)}"}]
    if errors:
        files.append({"partial_errors": errors})
    return files
