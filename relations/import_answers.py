"""Read answers produced by any LLM and turn them into a run for build.py.

  python relations/import_answers.py --run jev-v1 --model jev
  python relations/build.py --run jev-v1

Reads data/relations/answers/<run>/<ISO3>.json|.txt (text around the JSON is
ignored), validates them, and writes data/relations/raw/<run>/<ISO3>.json.
For any target with missing or invalid raters it writes a short follow-up
prompt to data/relations/answers/<run>/followup/<ISO3>.txt; save that answer
as <ISO3>.part2.json next to the first one and re-run this script.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from export_prompts import paste_prompt  # noqa: E402
from prompt import PROMPT_VERSION  # noqa: E402
from query import load_countries, raters_for, validate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ANS = ROOT / "data" / "relations" / "answers"
RAW = ROOT / "data" / "relations" / "raw"


def extract_ratings(text: str) -> list[dict]:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object found")
    data = json.loads(text[start:end + 1])
    return data["ratings"] if isinstance(data, dict) else data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--model", default="unknown", help="label for the model that answered")
    ap.add_argument("--seed", type=int, default=1, help="same seed used for export")
    args = ap.parse_args()

    countries = load_countries()
    by = {c["iso3"]: c for c in countries}
    src, dst = ANS / args.run, RAW / args.run
    dst.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in src.glob("*.*") if p.suffix in (".json", ".txt"))
    targets = sorted({p.name.split(".")[0] for p in files} & by.keys())
    if not targets:
        sys.exit(f"no answer files in {src}")
    complete = 0
    for code in targets:
        target = by[code]
        raters = raters_for(target, countries, args.seed)
        rows = []
        for p in sorted(src.glob(f"{code}.*")):
            try:
                rows += extract_ratings(p.read_text())
            except Exception as e:
                print(f"{p.name}: could not parse ({e})")
        good, missing = validate(rows, raters)
        out = {"target": code, "target_name": target["name"], "model": args.model, "effort": None,
               "prompt_version": PROMPT_VERSION,
               "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "usage": [], "ratings": [good[k] for k in sorted(good)]}
        (dst / f"{code}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
        if missing:
            fu = src / "followup"
            fu.mkdir(exist_ok=True)
            subset = [r for r in raters if r["iso3"] in set(missing)]
            (fu / f"{code}.txt").write_text(paste_prompt(target, subset))
            print(f"{code}: {len(good)}/{len(raters)} ok, {len(missing)} missing -> followup/{code}.txt")
        else:
            complete += 1
    print(f"{complete}/{len(targets)} targets complete; run `python relations/build.py --run {args.run}`")


if __name__ == "__main__":
    main()
