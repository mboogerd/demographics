"""Generate SYNTHETIC ratings so the map can be built and tested without API calls.

  python relations/demo.py && python relations/build.py --run demo

The numbers come from a crude bloc model plus noise. They are not model output
and say nothing real; the map shows a "synthetic demo data" banner for them.
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "relations" / "raw" / "demo"

BLOCS = {
    "west": "USA CAN GBR FRA DEU ITA ESP PRT NLD BEL LUX DNK NOR ISL SWE FIN POL CZE SVK HUN SVN HRV ROU BGR GRC "
            "EST LVA LTU IRL AUT CHE MLT CYP ALB MNE MKD JPN KOR AUS NZL ISR TWN XKX UKR MDA GEO",
    "russia": "RUS BLR PRK IRN SYR CUB NIC VEN KAZ KGZ TJK MLI BFA NER CAF ERI",
    "china": "CHN PAK KHM LAO MMR PRK",
    "arab": "SAU ARE QAT KWT BHR OMN EGY JOR MAR DZA TUN LBY IRQ LBN YEM SDN PSE MRT DJI SOM COM",
}
AFFINITY = {("west", "west"): 0.8, ("russia", "russia"): 0.72, ("china", "china"): 0.75, ("arab", "arab"): 0.65,
            ("west", "russia"): 0.25, ("west", "china"): 0.38, ("russia", "china"): 0.68, ("arab", "west"): 0.58,
            ("arab", "russia"): 0.52, ("arab", "china"): 0.58}
HOSTILE = [("ISR", "IRN"), ("IND", "PAK"), ("KOR", "PRK"), ("USA", "IRN"), ("RUS", "UKR"), ("ARM", "AZE"),
           ("CHN", "TWN"), ("SAU", "IRN"), ("ETH", "ERI"), ("USA", "PRK"), ("ISR", "PSE"), ("SRB", "XKX")]
BIG = set("USA CHN RUS IND DEU FRA GBR JPN BRA TUR SAU".split())


def main():
    countries = list(csv.DictReader(open(Path(__file__).parent / "countries.csv")))
    bloc = {}
    for b, codes in BLOCS.items():
        for c in codes.split():
            bloc.setdefault(c, b)
    hostile = {frozenset(p) for p in HOSTILE}
    rng = random.Random(7)
    OUT.mkdir(parents=True, exist_ok=True)
    for t in countries:
        ratings = []
        for r in countries:
            if r is t:
                continue
            a, b = bloc.get(r["iso3"]), bloc.get(t["iso3"])
            base = AFFINITY.get((a, b)) or AFFINITY.get((b, a)) or 0.52
            if frozenset((r["iso3"], t["iso3"])) in hostile:
                base = 0.08
            if t["iso3"] in BIG:
                base += 0.04 if base > 0.5 else -0.02
            val = lambda x, s=0.05: max(0, min(100, round(100 * (x + rng.gauss(0, s)))))  # noqa: E731
            emb = 0.6 if a and a == b else (0.35 if t["iso3"] in BIG else 0.1)
            ratings.append({"iso3": r["iso3"], "f": val(base), "d": val(base - 0.03), "a": val(base),
                            "e": val(emb, 0.08), "r": val(base), "c": val(0.6 if a or b else 0.3, 0.1),
                            "note": ""})
        (OUT / f"{t['iso3']}.json").write_text(json.dumps(
            {"target": t["iso3"], "target_name": t["name"], "model": "synthetic", "effort": None,
             "prompt_version": "demo", "demo": True, "usage": [], "ratings": ratings}))
    print(f"wrote {len(countries)} synthetic target files to {OUT}")


if __name__ == "__main__":
    main()
