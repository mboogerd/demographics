#!/usr/bin/env python3
"""Download the country-index data sources listed in sources.yaml.

Usage (from the repo root):
    python3 -m venv .venv && .venv/bin/pip install -r scripts/download/requirements.txt
    .venv/bin/python scripts/download/fetch.py                 # all free sources
    .venv/bin/python scripts/download/fetch.py --only wdi vdem # selected sources
    .venv/bin/python scripts/download/fetch.py --include-large # also multi-GB sources
    .venv/bin/python scripts/download/fetch.py --report-only   # rebuild the status report

Every source gets a folder data/raw/<id>/ with the downloaded files and a
_meta.json (urls, timestamps, sizes, sha256). The run writes data/status.json
and docs/data-status.md, which are committed; data/raw/ is gitignored.

Methods in sources.yaml:
  http        files: [{urls: [candidate, ...], name: optional, optional: bool,
                      headers: optional dict (e.g. Accept for SDMX CSV), timeout: seconds}]
              The first candidate URL that returns a non-HTML 200 wins.
  dataverse   server + doi: downloads every file of a Dataverse dataset.
  github      repo + ref + paths: raw files from a public GitHub repo.
  api         handler: a function in handlers.py.
  manual      Not downloadable without the person (registration, paid, no bulk).
  covered_by  Data already contained in another source (e.g. WDI).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlparse, unquote

import requests
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RAW = ROOT / "data" / "raw"
STATUS_JSON = ROOT / "data" / "status.json"
STATUS_MD = ROOT / "docs" / "data-status.md"

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36 demographics-data-fetch"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": UA, "Accept": "*/*"})


class FetchError(Exception):
    pass


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def filename_from(resp: requests.Response, url: str) -> str:
    cd = resp.headers.get("content-disposition", "")
    m = re.search(r"filename\*=(?:UTF-8'')?([^;]+)", cd) or re.search(r'filename="?([^";]+)"?', cd)
    if m:
        return unquote(m.group(1).strip())
    name = unquote(Path(urlparse(url).path).name)
    return name or "download"


def download(url: str, dest_dir: Path, name: str | None = None, max_mb: float = 3000,
             allow_html: bool = False, params: dict | None = None, headers: dict | None = None,
             timeout: int = 120) -> dict:
    """Stream url into dest_dir. Returns file info dict or raises FetchError."""
    try:
        resp = SESSION.get(url, stream=True, timeout=timeout, params=params, headers=headers or {},
                           allow_redirects=True)
    except requests.RequestException as e:
        raise FetchError(f"{url}: {type(e).__name__}: {e}") from e
    if resp.status_code != 200:
        resp.close()
        raise FetchError(f"{url}: HTTP {resp.status_code}")
    ctype = resp.headers.get("content-type", "")
    if "text/html" in ctype and not allow_html:
        resp.close()
        raise FetchError(f"{url}: got an HTML page (likely a landing/login page), not data")
    length = int(resp.headers.get("content-length") or 0)
    if length and length > max_mb * 1e6:
        resp.close()
        raise FetchError(f"{url}: {length/1e6:.0f} MB exceeds --max-mb {max_mb}")
    fname = name or filename_from(resp, url)
    dest_dir.mkdir(parents=True, exist_ok=True)
    tmp = dest_dir / (fname + ".part")
    size = 0
    with open(tmp, "wb") as f:
        for chunk in resp.iter_content(1 << 20):
            f.write(chunk)
            size += len(chunk)
            if size > max_mb * 1e6:
                f.close()
                tmp.unlink(missing_ok=True)
                raise FetchError(f"{url}: exceeded --max-mb {max_mb} while streaming")
    final = dest_dir / fname
    os.replace(tmp, final)
    return {
        "url": url,
        "final_url": resp.url,
        "file": str(final.relative_to(ROOT)),
        "bytes": size,
        "sha256": sha256(final),
        "last_modified": resp.headers.get("last-modified"),
        "content_type": ctype,
    }


def try_candidates(urls: list[str], dest: Path, name: str | None, max_mb: float, allow_html=False,
                   headers: dict | None = None, timeout: int = 120) -> dict:
    errors = []
    for u in urls:
        try:
            return download(u, dest, name=name, max_mb=max_mb, allow_html=allow_html, headers=headers,
                            timeout=timeout)
        except FetchError as e:
            errors.append(str(e))
    raise FetchError(" | ".join(errors))


# --------------------------------------------------------------------------- methods

def m_http(src: dict, dest: Path, args) -> list[dict]:
    files, errors = [], []
    for spec in src["files"]:
        try:
            files.append(try_candidates(spec["urls"], dest, spec.get("name"), args.max_mb,
                                        allow_html=spec.get("allow_html", False),
                                        headers=spec.get("headers"), timeout=spec.get("timeout", 120)))
        except FetchError as e:
            if spec.get("optional"):
                errors.append(f"(optional) {e}")
            else:
                errors.append(str(e))
    if errors and not files:
        raise FetchError(" || ".join(errors))
    if errors:
        files.append({"partial_errors": errors})
    return files


def m_dataverse(src: dict, dest: Path, args) -> list[dict]:
    server = src.get("server", "https://dataverse.harvard.edu")
    meta_url = f"{server}/api/datasets/:persistentId/"
    try:
        r = SESSION.get(meta_url, params={"persistentId": src["doi"]}, timeout=60)
    except requests.RequestException as e:
        raise FetchError(f"{meta_url}: {e}") from e
    if r.status_code != 200:
        raise FetchError(f"{meta_url}?persistentId={src['doi']}: HTTP {r.status_code}")
    data = r.json()["data"]
    latest = data["latestVersion"]
    (dest).mkdir(parents=True, exist_ok=True)
    (dest / "_dataverse.json").write_text(json.dumps(data, indent=1))
    want = src.get("include")  # optional regex on filename
    files, errors = [], []
    for f in latest["files"]:
        df = f["dataFile"]
        fname = df.get("originalFileName") or df["filename"]
        if want and not re.search(want, fname, re.I):
            continue
        if f.get("restricted"):
            errors.append(f"{fname}: restricted file (needs terms/guestbook)")
            continue
        url = f"{server}/api/access/datafile/{df['id']}"
        try:
            files.append(download(url + "?format=original", dest, name=fname, max_mb=args.max_mb))
        except FetchError:
            try:
                files.append(download(url, dest, name=fname, max_mb=args.max_mb))
            except FetchError as e:
                errors.append(str(e))
    if not files:
        raise FetchError("no files downloaded: " + " | ".join(errors))
    if errors:
        files.append({"partial_errors": errors})
    files.append({"version": f"{latest.get('versionNumber')}.{latest.get('versionMinorNumber')}",
                  "release_date": latest.get("releaseTime")})
    return files


def m_github(src: dict, dest: Path, args) -> list[dict]:
    repo, ref = src["repo"], src.get("ref", "HEAD")
    files, errors = [], []
    for p in src["paths"]:
        url = f"https://raw.githubusercontent.com/{repo}/{ref}/{p}"
        try:
            files.append(download(url, dest, name=Path(p).name, max_mb=args.max_mb))
        except FetchError as e:
            errors.append(str(e))
    if not files:
        raise FetchError(" | ".join(errors))
    if errors:
        files.append({"partial_errors": errors})
    return files


def m_api(src: dict, dest: Path, args) -> list[dict]:
    sys.path.insert(0, str(HERE))
    import handlers  # noqa: E402
    fn = getattr(handlers, src["handler"])
    return fn(src, dest, args, download=download, session=SESSION, root=ROOT)


METHODS = {"http": m_http, "dataverse": m_dataverse, "github": m_github, "api": m_api}


# --------------------------------------------------------------------------- driver

def load_sources() -> list[dict]:
    with open(HERE / "sources.yaml") as f:
        doc = yaml.safe_load(f)
    return doc["sources"]


def load_status() -> dict:
    if STATUS_JSON.exists():
        return json.loads(STATUS_JSON.read_text())
    return {}


def run_source(src: dict, args) -> dict:
    sid = src["id"]
    base = {k: src.get(k) for k in ("id", "name", "dimension", "licence", "access", "notes")}
    method = src["method"]
    if method == "manual":
        return {**base, "status": "needs_person", "reason": src.get("reason"),
                "signup_url": src.get("signup_url"), "checked": now()}
    if method == "covered_by":
        return {**base, "status": "covered", "covered_by": src.get("covered_by"), "checked": now()}
    if src.get("large") and not args.include_large:
        return {**base, "status": "skipped_large", "reason": src.get("reason") or "large; run with --include-large",
                "checked": now()}
    dest = RAW / sid
    t0 = time.time()
    try:
        files = METHODS[method](src, dest, args)
        partial = any("partial_errors" in f for f in files)
        status = "partial" if partial else "ok"
        info = {**base, "status": status, "files": files, "path": str(dest.relative_to(ROOT)),
                "version": src.get("version") or next((str(f["version"]) for f in files if f.get("version")), None),
                "downloaded": now(), "seconds": round(time.time() - t0, 1)}
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "_meta.json").write_text(json.dumps(info, indent=1))
        return info
    except FetchError as e:
        return {**base, "status": "failed", "error": str(e)[:2000], "checked": now()}
    except Exception as e:  # handler bugs should not kill the run
        return {**base, "status": "failed", "error": f"{type(e).__name__}: {e}"[:2000], "checked": now()}


def human(n: int | None) -> str:
    if not n:
        return ""
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def write_report(sources: list[dict], status: dict) -> None:
    order = {s["id"]: i for i, s in enumerate(sources)}
    rows = sorted(status.values(), key=lambda r: order.get(r["id"], 9999))
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    icon = {"ok": "✅ ok", "partial": "🟡 partial", "failed": "❌ failed", "needs_person": "👤 needs you",
            "covered": "↪ covered", "skipped_large": "⏭ large, skipped"}
    lines = [
        "# Data source status",
        "",
        f"_Generated by `scripts/download/fetch.py` on {now()}. Raw files live in `data/raw/<id>/` (gitignored); "
        "each folder has a `_meta.json` with URLs, sizes and sha256._",
        "",
        "**Summary:** " + ", ".join(f"{icon.get(k, k)}: {v}" for k, v in sorted(counts.items())),
        "",
        "| Dimension | Source | Status | Size | Version / date | Licence | Notes |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        files = [f for f in r.get("files", []) if "bytes" in f]
        size = human(sum(f["bytes"] for f in files)) if files else ""
        ver = r.get("version") or ""
        lm = [f.get("last_modified") for f in files if f.get("last_modified")]
        if not ver and lm:
            ver = "server date " + lm[0]
        if r["status"] in ("ok", "partial"):
            ver = (ver + f"; fetched {r.get('downloaded', '')[:10]}").strip("; ")
        note = r.get("notes") or ""
        if r["status"] == "failed":
            note = (r.get("error") or "")[:300]
        elif r["status"] == "needs_person":
            note = (r.get("reason") or "") + (f" Sign-up: {r['signup_url']}" if r.get("signup_url") else "")
        elif r["status"] == "covered":
            note = f"Included in `{r.get('covered_by')}`. " + note
        elif r["status"] == "skipped_large":
            note = r.get("reason") or ""
        elif r["status"] == "partial":
            errs = [e for f in r.get("files", []) for e in f.get("partial_errors", [])]
            note = (note + " Missing: " + "; ".join(errs)[:300]).strip()
        note = note.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {r.get('dimension') or ''} | {r.get('name')} (`{r['id']}`) | {icon.get(r['status'], r['status'])} "
                     f"| {size} | {ver} | {r.get('licence') or ''} | {note} |")
    STATUS_MD.parent.mkdir(parents=True, exist_ok=True)
    STATUS_MD.write_text("\n".join(lines) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="source ids to run")
    ap.add_argument("--skip-ok", action="store_true", help="skip sources already ok in data/status.json")
    ap.add_argument("--include-large", action="store_true")
    ap.add_argument("--max-mb", type=float, default=3000, help="max size per file in MB")
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()

    sources = load_sources()
    ids = [s["id"] for s in sources]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        sys.exit(f"duplicate ids in sources.yaml: {dupes}")
    status = load_status()
    status = {k: v for k, v in status.items() if k in ids}

    if not args.report_only:
        for src in sources:
            if args.only and src["id"] not in args.only:
                continue
            if args.skip_ok and status.get(src["id"], {}).get("status") == "ok":
                continue
            print(f"[{src['id']}] {src['name']} ...", flush=True)
            res = run_source(src, args)
            status[src["id"]] = res
            msg = res["status"] + (": " + res["error"][:200] if res.get("error") else "")
            print(f"    -> {msg}", flush=True)
            STATUS_JSON.parent.mkdir(parents=True, exist_ok=True)
            STATUS_JSON.write_text(json.dumps(status, indent=1, ensure_ascii=False))
    # sources never run still appear in the report
    for s in sources:
        status.setdefault(s["id"], {"id": s["id"], "name": s["name"], "dimension": s.get("dimension"),
                                    "licence": s.get("licence"), "status": "not_run"})
    write_report(sources, status)
    print(f"report: {STATUS_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
