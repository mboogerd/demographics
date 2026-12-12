# Country relations survey and map

Asks a model, once per **target** country, how every other country's state stands toward it.
Stacking the 197 answers gives a directed matrix `M[rater, target]` on 0-1
(0 hostile, 0.5 neutral or thin, 1 unshakeable bond), and the map visualises it.

- `jev.py`: **the main path.** Runs the survey on TypeSafe's Jev decision model. Per target, one shared
  state plus four Score questions per rater (friendliness, dependability, alignment, embeddedness),
  each with five levels described as situations. Robustness is combined from these in `build.py`
  (`composite()`), following TypeSafe's advice to keep questions atomic and decide in code.
  Needs `pip install typesafe-sdk` and `TYPESAFE_API_KEY`. All question wording lives in `jev.py`.
- `prompt.py` (generative-LLM path): the exact question, calibration anchors, and JSON output schema (versioned).
  Six scores per pair: friendliness, dependability, alignment, embeddedness,
  **robustness** (the headline: friendly AND dependable AND likely to survive a shock), confidence.
- `countries.csv`: 193 UN members plus Palestine, Holy See, Taiwan, Kosovo.
- `export_prompts.py`: writes one paste-ready prompt per target to `data/relations/prompts/v1/<ISO3>.txt`
  (plus `prompts.jsonl` with system/user/JSON schema for API use). Works with any LLM.
- `import_answers.py`: reads answers saved as `data/relations/answers/<run>/<ISO3>.json` (or `.txt`),
  validates them, and writes follow-up prompts for any raters the model skipped.
- `query.py` (optional): runs the survey directly against Claude's API (`run` synchronously, or `batch-submit`/`batch-collect` at half price).
  Rater order is shuffled per target; missing raters are re-asked; runs resume.
- `build.py`: matrices, metrics (inbound/outbound means, PageRank on positive and negative ties,
  eigenvector centrality, divisiveness, asymmetry), consistency checks (`checks.md`), and the map data.
- `demo.py`: synthetic data to test the map without API calls. Not real.

```sh
# Jev
pip install typesafe-sdk numpy
python relations/jev.py --targets NLD,USA,IRN,BRA,KEN --run jev-pilot
python relations/build.py --run jev-pilot

# or any generative LLM, by hand
pip install numpy
python relations/export_prompts.py                    # prompts for all 197 targets
# ask the model each prompt; save replies to data/relations/answers/pilot/<ISO3>.json
python relations/import_answers.py --run pilot --model <model name>
python relations/build.py --run pilot
open web/relations/index.html     # pick the run in the dropdown
```

Re-run a few targets into a second run name and pass `--compare` to `build.py` for a test-retest score.
