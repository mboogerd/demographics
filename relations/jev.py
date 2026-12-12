"""Run the relations survey on TypeSafe's Jev decision model.

Jev doesn't generate text: it answers typed questions about a "state". So per
TARGET country the state describes the target and the survey rules, and every
other country (the RATER) gets one Score question per dimension. All questions
about one target share the state, so one target is one call (split into chunks
only if there are too many questions for one request).

Atomic dimensions (Jev scores each on 5 described levels, 0-4, rescaled to 0-1):
  f friendliness, d dependability, a alignment, e embeddedness
Combined in code (build.py, per TypeSafe's composite-scoring guidance):
  r robustness = composite of f, d, a, e;  c = mean Jev confidence.
Every HTTP exchange (request body and response body and headers; never the
request headers, which carry the key) is saved in <run>/http/<ISO3>-<chunk>.json.
Jev's limit is 64k tokens per request (state + all questions), so each target
is split into a few requests of --max-questions questions sharing one state.

  pip install typesafe-sdk numpy
  # TYPESAFE_API_KEY must be set in the environment
  python relations/jev.py --targets NLD,USA,IRN,BRA,KEN --run jev-pilot
  python relations/jev.py --all --run jev-v1
  python relations/build.py --run jev-pilot
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from query import load_countries, pick_targets  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "relations" / "raw"
JEV_PROMPT_VERSION = "jev-v1"
PRICE_PER_M_INPUT = 0.042  # USD per million input tokens; output is free

def make_state(target: dict) -> dict:
    return {
        "survey": "International relations, as of the most recent information available.",
        "target_country": target["name"],
        "direction": f"Every question is about how one other country relates to {sentence_name(target)}. "
                     f"Judge that country's stance toward {sentence_name(target)}, not the reverse.",
        "what_counts": "A country means its government and foreign-policy establishment, judged mainly "
                       "by what it does (treaties, UN votes, sanctions, aid, arms deliveries, troop "
                       "deployments, diplomatic recognition, conduct in past crises) and only secondarily "
                       "by what it says.",
        "baseline": "Most pairs of small, distant countries have little relationship. That is neutral, "
                    "not hostile.",
    }

# Each dimension: instructions and five levels (low to high), described as
# situations rather than degrees, per Jev's guidance on Score criteria.
QUESTIONS = {
    "f": (
        "How does the government of {R} behave toward {T} today?",
        [
            "Hostile: {R} is at war with {T}, or actively works to harm or destabilize it "
            "(attacks, proxy conflict, refusing to recognize it, cutting all ties).",
            "Adversarial: {R} sanctions {T}, uses hostile rhetoric, expels its diplomats, "
            "or treats it as a rival, but there is no fighting.",
            "Neutral or distant: correct but limited contact; {T} is not a priority for {R}, "
            "or relations are mixed.",
            "Friendly: {R} cooperates regularly with {T}, with positive official visits, "
            "supportive statements and agreements.",
            "Close friend: {R} treats {T} as one of its closest partners, with deep trust and coordination.",
        ],
    ),
    "d": (
        "If {T} faced a serious crisis (an invasion, sanctions, economic collapse, a disaster), "
        "how would {R} act?",
        [
            "{R} would exploit the crisis or join {T}'s opponents.",
            "{R} would probably side against {T}, or quietly back away from its commitments.",
            "{R} would stay out of it, beyond routine statements or humanitarian gestures.",
            "{R} would reliably give {T} diplomatic, economic, or material support.",
            "{R} would stand by {T} at real cost to itself, as a treaty ally or proven partner.",
        ],
    ),
    "a": (
        "How far do {R}'s strategic interests and political values line up with those of {T}?",
        [
            "Opposed: rival blocs; each sees the other as a threat and they vote against each "
            "other on core issues.",
            "Mostly divergent: {R} and {T} are in different camps on most major international questions.",
            "Mixed or unrelated: they agree on some issues and differ on others, or rarely interact.",
            "Mostly aligned: similar positions on most major questions, the same broad camp.",
            "Near-identical: same alliances, same threat perceptions, similar political systems.",
        ],
    ),
    "e": (
        "How thick and hard to unwind are {R}'s ties to {T}, whether or not they are friendly?",
        [
            "Almost no ties: little trade, no treaties, few people moving between them.",
            "Thin ties: some trade or diplomatic contact that {R} could easily replace.",
            "Substantial ties: meaningful trade or investment, several agreements, some migration.",
            "Strong ties: {T} is a major trade partner of {R}, with shared institutions or security "
            "arrangements, or a large diaspora.",
            "Deeply interwoven: shared alliance or union membership, heavy economic dependence, "
            "shared institutions.",
        ],
    ),
}


# Names that read better with "the" in a sentence.
THE = {"NLD", "USA", "GBR", "PHL", "BHS", "GMB", "COD", "CAF", "ARE", "COM", "MDV", "MHL", "SLB", "VAT", "DOM"}


def sentence_name(c: dict) -> str:
    return f"the {c['name']}" if c["iso3"] in THE else c["name"]


class RecordingTransport:
    """httpx2 transport wrapper that keeps the exact request and response bodies.

    Request headers are never recorded (they carry the API key). Each thread
    collects its own exchanges, so concurrent targets don't mix.
    """

    def __init__(self):
        import httpx2

        self._httpx = httpx2
        self._inner = httpx2.HTTPTransport(retries=0)
        self._local = threading.local()

    def take(self) -> list[dict]:
        out, self._local.log = getattr(self._local, "log", []), []
        return out

    def handle_request(self, request):
        sent = request.read()
        resp = self._inner.handle_request(request)
        body = resp.read()  # decoded bytes
        if not hasattr(self._local, "log"):
            self._local.log = []
        self._local.log.append({
            "request": {"method": request.method, "url": str(request.url), "body": _maybe_json(sent)},
            "response": {"status": resp.status_code,
                         "headers": {k: v for k, v in resp.headers.items()
                                     if k.lower() not in ("set-cookie",)},
                         "body": _maybe_json(body)},
            "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        headers = [(k, v) for k, v in resp.headers.items()
                   if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")]
        return self._httpx.Response(resp.status_code, headers=headers, content=body,
                                    request=request, extensions=resp.extensions)

    def close(self):
        self._inner.close()


def _maybe_json(b: bytes):
    try:
        return json.loads(b)
    except Exception:
        return b.decode("utf-8", "replace")


def build_questions(target: dict, raters: list[dict]):
    from typesafe_sdk import Score

    qs = {}
    for r in raters:
        for dim, (instr, levels) in QUESTIONS.items():
            fill = dict(R=sentence_name(r), T=sentence_name(target))
            qs[f"{r['iso3']}.{dim}"] = Score(
                instructions=instr.format(**fill), criteria=[lv.format(**fill) for lv in levels]
            )
    return qs


def run_target(client, target, countries, args, run_dir: Path, recorder=None) -> str:
    raters = [c for c in countries if c["iso3"] != target["iso3"]]
    state = make_state(target)
    per_chunk = max(1, args.max_questions // len(QUESTIONS))
    rows = {r["iso3"]: {"iso3": r["iso3"], "note": ""} for r in raters}
    usage, model = [], None
    for i in range(0, len(raters), per_chunk):
        chunk = raters[i:i + per_chunk]
        try:
            res = client.system_one(state, build_questions(target, chunk), timeout=args.timeout)
        finally:
            if recorder is not None:  # every HTTP attempt, including retries and errors
                http_dir = run_dir / "http"
                http_dir.mkdir(exist_ok=True)
                (http_dir / f"{target['iso3']}-{i // per_chunk:02d}.json").write_text(
                    json.dumps(recorder.take(), indent=1, ensure_ascii=False))
        model = res.model
        usage.append({"input_tokens": res.usage.input_tokens, "output_tokens": res.usage.output_tokens})
        for name, ans in res.answers.items():
            iso, dim = name.split(".")
            top = len(QUESTIONS[dim][1]) - 1
            rows[iso][dim] = round(ans.score / top, 4)
            rows[iso][f"{dim}_conf"] = round(ans.confidence, 4)
            rows[iso][f"{dim}_p"] = [round(ans.probabilities[k], 4) for k in range(top + 1)]
    ratings = [r for r in rows.values() if all(d in r for d in QUESTIONS)]
    out = {
        "target": target["iso3"], "target_name": target["name"], "model": model or "jev",
        "effort": None, "prompt_version": JEV_PROMPT_VERSION, "scale": "unit",
        "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "usage": usage, "ratings": ratings,
    }
    (run_dir / f"{target['iso3']}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    tokens = sum(u["input_tokens"] for u in usage)
    return f"{target['iso3']}: {len(ratings)}/{len(raters)} raters, {tokens:,} input tokens, " \
           f"${tokens * PRICE_PER_M_INPUT / 1e6:.4f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--targets")
    g.add_argument("--all", action="store_true")
    ap.add_argument("--run", required=True)
    ap.add_argument("--model", default=None, help="Jev model id (default: SDK default, jev-latest)")
    ap.add_argument("--max-questions", type=int, default=240,
                    help="questions per request (64k-token request limit); lower if rejected")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--dry-run", action="store_true", help="print one target's state and first questions")
    args = ap.parse_args()

    countries = load_countries()
    targets = pick_targets(countries, args)
    if args.dry_run:
        t = targets[0]
        print(json.dumps(make_state(t), indent=1))
        qs = build_questions(t, [c for c in countries if c["iso3"] != t["iso3"]][:1])
        for k, q in qs.items():
            print(k, "|", q.instructions)
            for i, lv in enumerate(q.criteria):
                print(f"   {i}: {lv}")
        print(f"\n{len(QUESTIONS) * (len(countries) - 1)} questions per target, {len(targets)} targets")
        return

    import httpx2
    from typesafe_sdk import TypeSafeClient  # reads TYPESAFE_API_KEY from the environment

    recorder = RecordingTransport()
    kw = dict(http_client=httpx2.Client(transport=recorder, timeout=args.timeout), compression=False)
    if args.model:
        kw["model"] = args.model
    client = TypeSafeClient(**kw)
    run_dir = RAW / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    todo = [t for t in targets if not (run_dir / f"{t['iso3']}.json").exists()]
    print(f"{len(todo)} targets to query")
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(run_target, client, t, countries, args, run_dir, recorder): t for t in todo}
        for fut in as_completed(futs):
            try:
                print(fut.result(), flush=True)
            except Exception as e:
                print(f"{futs[fut]['iso3']}: FAILED {e!r}", flush=True)
    files = [json.loads(p.read_text()) for p in run_dir.glob("[A-Z][A-Z][A-Z].json")]
    tok = sum(u["input_tokens"] for f in files for u in f["usage"])
    print(f"{len(files)} targets saved; {tok:,} input tokens, about ${tok * PRICE_PER_M_INPUT / 1e6:.3f} so far")


if __name__ == "__main__":
    main()
