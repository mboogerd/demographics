"""Write one self-contained prompt per target country, for any LLM.

  python relations/export_prompts.py            # all 197 targets
  python relations/export_prompts.py --targets NLD,USA

Writes data/relations/prompts/<prompt_version>/
  <ISO3>.txt      paste-ready prompt (instructions + rater list + answer format)
  prompts.jsonl   one line per target {id, system, user, schema} for API use

Save each answer as data/relations/answers/<run>/<ISO3>.json (or .txt; any
text around the JSON is ignored), then run import_answers.py.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from prompt import PROMPT_VERSION, SYSTEM_PROMPT, build_user_prompt, output_schema  # noqa: E402
from query import load_countries, pick_targets, raters_for  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "relations" / "prompts" / PROMPT_VERSION

FORMAT = """\
ANSWER FORMAT: reply with only a JSON object, no other text, shaped like:
{"ratings": [
  {"iso3": "XXX", "f": 50, "d": 50, "a": 50, "e": 10, "r": 50, "c": 30, "note": ""},
  ...
]}
One object per rater, all six scores as integers 0-100, "note" a string \
(empty unless r is below 30 or above 80).
"""


def paste_prompt(target, raters) -> str:
    return f"{SYSTEM_PROMPT}\n{build_user_prompt(target, raters)}\n{FORMAT}"


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--targets", help="comma-separated ISO3 codes (default: all)")
    ap.add_argument("--seed", type=int, default=1, help="rater-order shuffle seed")
    args = ap.parse_args()
    args.all = not args.targets

    countries = load_countries()
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for t in pick_targets(countries, args):
        raters = raters_for(t, countries, args.seed)
        (OUT / f"{t['iso3']}.txt").write_text(paste_prompt(t, raters))
        lines.append(json.dumps({
            "id": t["iso3"],
            "system": SYSTEM_PROMPT,
            "user": build_user_prompt(t, raters) + "\n" + FORMAT,
            "schema": output_schema([r["iso3"] for r in raters]),
        }, ensure_ascii=False))
    (OUT / "prompts.jsonl").write_text("\n".join(lines) + "\n")
    print(f"wrote {len(lines)} prompts to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
