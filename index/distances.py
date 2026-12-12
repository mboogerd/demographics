"""Country-to-country distances for the external-security pillar (index/network.py).

Natural Earth 1:50m admin-0 polygons (public domain) -> index/country_distances.csv.gz
with, for every pair of the 197 states: the shortest border-to-border distance (km, 0 for
neighbours) and the distance between label points (km). Run once; the output is committed.

    curl -L -o /tmp/ne.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson
    python index/distances.py /tmp/ne.geojson
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
R_EARTH = 6371.0
U = pd.read_csv(ROOT / "relations/countries.csv", dtype=str).iso3.tolist()


def xyz(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat)
    return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]


def chord_to_km(c):
    return 2 * R_EARTH * np.arcsin(np.clip(c / 2, 0, 1))


gj = json.load(open(sys.argv[1]))
pts, label = {}, {}
for f in gj["features"]:
    p = f["properties"]
    iso = next((p[k] for k in ("ISO_A3", "ISO_A3_EH", "ADM0_A3") if p.get(k) and p[k] != "-99"), None)
    iso = {"KOS": "XKX", "SDS": "SSD", "SAH": "ESH"}.get(iso, iso)
    if iso not in U:
        continue
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    v = np.vstack([np.asarray(ring) for poly in polys for ring in poly])[:, :2]
    pts[iso] = np.vstack([pts[iso], v]) if iso in pts else v
    label[iso] = (p["LABEL_X"], p["LABEL_Y"])
missing = [c for c in U if c not in pts]
print("no polygon:", missing)

isos = sorted(pts)
trees = {i: cKDTree(xyz(*pts[i].T)) for i in isos}
rows = []
for a_i, a in enumerate(isos):
    Pa = xyz(*pts[a].T)
    la = xyz(*np.array([label[a]]).T)
    for b in isos[a_i + 1:]:
        d, _ = trees[b].query(Pa, k=1)
        lb = xyz(*np.array([label[b]]).T)
        rows.append((a, b, round(float(chord_to_km(d.min())), 1), round(float(chord_to_km(np.linalg.norm(la - lb))), 1)))
D = pd.DataFrame(rows, columns=["a", "b", "border_km", "label_km"])
D.to_csv(ROOT / "index/country_distances.csv.gz", index=False)
print(len(D), "pairs; neighbours (<5 km):", (D.border_km < 5).sum())
