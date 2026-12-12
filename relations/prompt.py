"""Prompt and output schema for the country-relations survey.

One request per TARGET country. The model rates, for every other country X,
how X's state relates to the target: X -> target. Stacking the answers for all
targets gives the full directed N x N matrix, where M[rater, target] is how the
rater stands toward the target.

Scores are integers 0-100 in the model output (cheaper and better calibrated
than floats) and divided by 100 downstream to get the 0-1 scale.
"""

from __future__ import annotations

PROMPT_VERSION = "v1"

# Sub-scores, in output order. Keys are short to keep output tokens down.
DIMENSIONS = {
    "f": "friendliness",
    "d": "dependability",
    "a": "alignment",
    "e": "embeddedness",
    "r": "robustness",
    "c": "confidence",
}

SYSTEM_PROMPT = """\
You are an expert analyst of international relations producing a structured \
dataset. You will be given one TARGET country. For EVERY other country in the \
provided list (the RATER), score how the rater's state relates to the target.

Direction matters. You are scoring the rater's stance toward the target \
(rater -> target), not the reverse and not an average of both. Relations are \
often asymmetric: a small state can depend heavily on a large one that barely \
thinks about it, or one side can be warmer than the other.

Whose stance: the rater's government and foreign-policy establishment, as \
revealed mainly by behavior (votes, treaties, aid, arms, sanctions, troop \
deployments, diplomatic recognition, crisis conduct) and only secondarily by \
rhetoric. Not public opinion, unless it visibly constrains policy. Score the \
current state of affairs as of the end of your knowledge; weight recent years \
most, and use older history only where it still shapes behavior.

Score each pair on these dimensions, every one an integer from 0 to 100:

f  friendliness: the rater's attitude and conduct toward the target.
     0  open hostility: at war, or actively trying to harm or destabilize it
    25  adversarial: sanctions, hostile rhetoric, proxy competition
    50  neutral, indifferent, or barely any relationship
    75  warm: good partners, regular cooperation, positive rhetoric
   100  closest friend: treats the target as family

d  dependability: if the target were in a crisis (invaded, sanctioned, \
economic collapse, disaster), how reliably would the rater stand by it, \
judged on its track record and commitments?
     0  would actively exploit the target's weakness or join its opponents
    25  likely to side against it, or to defect from commitments
    50  would stay out of it; no expectation either way
    75  would reliably provide diplomatic, economic, or material support
   100  ironclad: treaty-bound and proven willing to fight or pay for it

a  alignment: how far the rater's strategic interests and governing values \
line up with the target's (blocs, UN voting, threat perceptions, regime type).
     0  fundamentally opposed   50  unrelated or mixed   100  near-identical

e  embeddedness: how thick and hard to unwind the ties are, seen from the \
rater's side (alliances, treaties, trade and investment dependence, \
migration and diaspora, shared institutions, energy, security cooperation). \
This is about depth, not warmth: two hostile neighbors can still be deeply \
entangled.
     0  essentially no ties   50  substantial ties   100  deeply interwoven

r  robustness: your overall judgment of how robust a positive relationship \
the rater has toward the target, meaning friendly AND dependable AND likely \
to survive a shock such as a change of government or a crisis. Integrate \
f and d first, adjusted by a and e. Same anchors as f: 0 hostile, 50 \
neutral or thin, 100 an unshakeable bond. A warm but shallow tie should sit \
below a warm tie that is also deep and proven.

c  confidence: how well you actually know this specific pair. Use low values \
(below 40) for pairs where you are mostly inferring from regional or bloc \
patterns, which is normal for many pairs of small, distant states.

Calibration rules:
- Most pairs of distant small states have little relationship: roughly f 50, \
d 50, a 50 +/- bloc effects, e 0-15, r 45-55, low c. Do not invent warmth or \
hostility for them. Reserve scores beyond 15 and 85 for clearly exceptional \
relationships.
- Use the whole scale where it is earned. Wars, formal alliances, \
non-recognition, and sanctions regimes should show up clearly.
- Judge each pair on its own merits; do not anchor on neighboring rows.
- Rate every rater in the list exactly once, using its ISO 3166 alpha-3 code \
as given. Do not include the target itself.
- "note": at most 8 words naming the main driver, only when r is below 30 \
or above 80; otherwise an empty string.
"""

USER_TEMPLATE = """\
TARGET: {target_name} ({target_iso3})

Score every RATER below on its stance toward {target_name}. There are \
{n_raters} raters; return exactly {n_raters} ratings.

RATERS (iso3: name):
{rater_lines}
"""


def build_user_prompt(target: dict, raters: list[dict]) -> str:
    lines = "\n".join(f"{r['iso3']}: {r['name']}" for r in raters)
    return USER_TEMPLATE.format(
        target_name=target["name"],
        target_iso3=target["iso3"],
        n_raters=len(raters),
        rater_lines=lines,
    )


def output_schema(rater_codes: list[str]) -> dict:
    """JSON schema for structured output. The iso3 enum stops invented codes."""
    score = {"type": "integer"}
    rating = {
        "type": "object",
        "properties": {
            "iso3": {"type": "string", "enum": sorted(rater_codes)},
            **{k: score for k in DIMENSIONS},
            "note": {"type": "string"},
        },
        "required": ["iso3", *DIMENSIONS, "note"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"ratings": {"type": "array", "items": rating}},
        "required": ["ratings"],
        "additionalProperties": False,
    }
