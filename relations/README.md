# Country relations survey and map

Asks Claude, once per **target** country, how every other country's state stands toward it.
Stacking the 197 answers gives a directed matrix `M[rater, target]` on 0-1
(0 hostile, 0.5 neutral or thin, 1 unshakeable bond), and the map visualises it.

- `prompt.py`: the exact question, calibration anchors, and JSON output schema (versioned).
  Six scores per pair: friendliness, dependability, alignment, embeddedness,
  **robustness** (the headline: friendly AND dependable AND likely to survive a shock), confidence.
- `countries.csv`: 193 UN members plus Palestine, Holy See, Taiwan, Kosovo.
- `query.py`: runs the survey (`run` synchronously, or `batch-submit`/`batch-collect` at half price).
  Rater order is shuffled per target; missing raters are re-asked; runs resume.
- `build.py`: matrices, metrics (inbound/outbound means, PageRank on positive and negative ties,
  eigenvector centrality, divisiveness, asymmetry), consistency checks (`checks.md`), and the map data.
- `demo.py`: synthetic data to test the map without API calls. Not real.

```sh
pip install anthropic numpy
ant auth login            # or set ANTHROPIC_API_KEY
python relations/query.py run --targets NLD,USA,IRN,BRA,KEN --run pilot
python relations/build.py --run pilot
open web/relations/index.html     # pick the run in the dropdown
```

Re-run a few targets into a second run name and pass `--compare` to `build.py` for a test-retest score.
