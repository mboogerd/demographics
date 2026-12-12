"""Query Claude once per target country and save the raw ratings.

Examples
  # pilot: three targets, synchronous
  python relations/query.py run --targets NLD,USA,IRN --run pilot

  # everything, via the Message Batches API (50% cheaper, async)
  python relations/query.py batch-submit --all --run full-v1
  python relations/query.py batch-collect --run full-v1

Output: data/relations/raw/<run>/<ISO3>.json, one file per target, plus
<run>/meta.json. Existing target files are skipped, so a run can be resumed.

Optional: only needed to query Claude directly. For any other LLM use
export_prompts.py and import_answers.py. Auth: `ant auth login` or ANTHROPIC_API_KEY.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from prompt import DIMENSIONS, PROMPT_VERSION, SYSTEM_PROMPT, build_user_prompt, output_schema  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "relations" / "raw"
COUNTRIES = Path(__file__).parent / "countries.csv"

# $ per million tokens (input, output); see the Claude pricing page.
PRICES = {
    "claude-opus-5-5": (4.0, 20.0),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-2": (8.0, 40.0),
}


def load_countries() -> list[dict]:
    with open(COUNTRIES, newline="") as f:
        return list(csv.DictReader(f))


def pick_targets(countries, args) -> list[dict]:
    if args.all:
        return countries
    wanted = [t.strip().upper() for t in args.targets.split(",") if t.strip()]
    by = {c["iso3"]: c for c in countries}
    missing = [t for t in wanted if t not in by]
    if missing:
        sys.exit(f"unknown iso3: {missing}")
    return [by[t] for t in wanted]


def raters_for(target, countries, seed: int, only: set[str] | None = None) -> list[dict]:
    raters = [c for c in countries if c["iso3"] != target["iso3"] and (only is None or c["iso3"] in only)]
    # Shuffle per target so list position can't systematically bias any country.
    random.Random(f"{seed}-{target['iso3']}").shuffle(raters)
    return raters


def request_params(target, raters, args) -> dict:
    return dict(
        model=args.model,
        max_tokens=64000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_user_prompt(target, raters)}],
        thinking={"type": "adaptive"},
        output_config={
            "effort": args.effort,
            "format": {"type": "json_schema", "schema": output_schema([r["iso3"] for r in raters])},
        },
    )


def validate(ratings: list[dict], raters: list[dict]) -> tuple[dict, list[str]]:
    """Return {iso3: rating} for valid rows and the list of raters still missing."""
    expected = {r["iso3"] for r in raters}
    good = {}
    for row in ratings:
        code = row.get("iso3")
        if code not in expected or code in good:
            continue
        if all(isinstance(row.get(k), int) and 0 <= row[k] <= 100 for k in DIMENSIONS):
            good[code] = row
    return good, sorted(expected - good.keys())


def parse_message(msg) -> list[dict]:
    if msg.stop_reason == "refusal":
        raise RuntimeError(f"refused: {getattr(msg, 'stop_details', None)}")
    if msg.stop_reason == "max_tokens":
        raise RuntimeError("hit max_tokens")
    text = next(b.text for b in msg.content if b.type == "text")
    return json.loads(text)["ratings"]


def usage_dict(msg) -> dict:
    u = msg.usage
    return {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens}


def save_target(run_dir: Path, target, ratings: dict, usage: list[dict], args):
    out = {
        "target": target["iso3"],
        "target_name": target["name"],
        "model": args.model,
        "effort": args.effort,
        "prompt_version": PROMPT_VERSION,
        "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "usage": usage,
        "ratings": [ratings[k] for k in sorted(ratings)],
    }
    (run_dir / f"{target['iso3']}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))


def cost(usage: list[dict], model: str, batch=False) -> float:
    pin, pout = PRICES.get(model, (0, 0))
    c = sum(u["input_tokens"] * pin + u["output_tokens"] * pout for u in usage) / 1e6
    return c / 2 if batch else c


# ---------------------------------------------------------------- sync mode

def query_target(client, target, countries, args, run_dir: Path) -> str:
    raters = raters_for(target, countries, args.seed)
    usage, got = [], {}
    for attempt in range(3):
        todo = raters if not got else raters_for(target, countries, args.seed, only=set(missing))
        with client.beta.messages.stream(
            **request_params(target, todo, args),
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        ) as stream:
            msg = stream.get_final_message()
        usage.append(usage_dict(msg))
        good, _ = validate(parse_message(msg), todo)
        got.update(good)
        _, missing = validate(list(got.values()), raters)
        if not missing:
            break
    save_target(run_dir, target, got, usage, args)
    return f"{target['iso3']}: {len(got)}/{len(raters)} raters, ${cost(usage, args.model):.2f}" + (
        f", missing {missing}" if missing else ""
    )


def cmd_run(args):
    import anthropic

    countries = load_countries()
    run_dir = RAW / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    targets = [t for t in pick_targets(countries, args) if not (run_dir / f"{t['iso3']}.json").exists()]
    print(f"{len(targets)} targets to query with {args.model} (effort {args.effort})")
    client = anthropic.Anthropic()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(query_target, client, t, countries, args, run_dir): t for t in targets}
        for fut in as_completed(futs):
            try:
                print(fut.result(), flush=True)
            except Exception as e:  # keep going; rerun picks up failures
                print(f"{futs[fut]['iso3']}: FAILED {e!r}", flush=True)
    report_cost(run_dir)


# ---------------------------------------------------------------- batch mode

def cmd_batch_submit(args):
    import anthropic
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request

    countries = load_countries()
    run_dir = RAW / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    targets = [t for t in pick_targets(countries, args) if not (run_dir / f"{t['iso3']}.json").exists()]
    reqs = [
        Request(
            custom_id=t["iso3"],
            params=MessageCreateParamsNonStreaming(**request_params(t, raters_for(t, countries, args.seed), args)),
        )
        for t in targets
    ]
    batch = anthropic.Anthropic().messages.batches.create(requests=reqs)
    meta = {"batch_id": batch.id, "model": args.model, "effort": args.effort, "seed": args.seed}
    (run_dir / "batch.json").write_text(json.dumps(meta, indent=1))
    print(f"submitted {len(reqs)} requests as {batch.id}; collect with: batch-collect --run {args.run}")


def cmd_batch_collect(args):
    import anthropic

    countries = load_countries()
    by = {c["iso3"]: c for c in countries}
    run_dir = RAW / args.run
    meta = json.loads((run_dir / "batch.json").read_text())
    args.model, args.effort, args.seed = meta["model"], meta["effort"], meta["seed"]
    client = anthropic.Anthropic()
    while True:
        b = client.messages.batches.retrieve(meta["batch_id"])
        if b.processing_status == "ended":
            break
        print(f"status {b.processing_status}: {b.request_counts}; waiting 60s", flush=True)
        time.sleep(60)
    for res in client.messages.batches.results(meta["batch_id"]):
        target = by[res.custom_id]
        if res.result.type != "succeeded":
            print(f"{res.custom_id}: {res.result.type}")
            continue
        raters = raters_for(target, countries, args.seed)
        try:
            good, missing = validate(parse_message(res.result.message), raters)
        except Exception as e:
            print(f"{res.custom_id}: {e!r}")
            continue
        save_target(run_dir, target, good, [usage_dict(res.result.message)], args)
        print(f"{res.custom_id}: {len(good)}/{len(raters)}" + (f" missing {missing}" if missing else ""))
    print("Targets with missing raters can be topped up by deleting their file and using `run`.")
    report_cost(run_dir, batch=True)


def report_cost(run_dir: Path, batch=False):
    files = [json.loads(p.read_text()) for p in run_dir.glob("[A-Z][A-Z][A-Z].json")]
    if not files:
        return
    usage = [u for f in files for u in f["usage"]]
    total = cost(usage, files[0]["model"], batch)
    print(f"{len(files)} targets saved in {run_dir}; approx ${total:.2f} so far "
          f"(${total / len(files):.2f}/target, ~${total / len(files) * len(load_countries()):.0f} for all)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("run", "batch-submit", "batch-collect"):
        s = sub.add_parser(name)
        s.add_argument("--run", required=True, help="run name; output in data/relations/raw/<run>/")
        if name != "batch-collect":
            g = s.add_mutually_exclusive_group(required=True)
            g.add_argument("--targets", help="comma-separated ISO3 codes")
            g.add_argument("--all", action="store_true")
            s.add_argument("--model", default="claude-opus-5-5")
            s.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
            s.add_argument("--seed", type=int, default=1)
        if name == "run":
            s.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    {"run": cmd_run, "batch-submit": cmd_batch_submit, "batch-collect": cmd_batch_collect}[args.cmd](args)


if __name__ == "__main__":
    main()
