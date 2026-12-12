# data/

- `raw/<source-id>/` holds downloaded files, one folder per source in
  `scripts/download/sources.yaml`, each with a `_meta.json` (URLs, sizes,
  sha256, download time). It is gitignored: rebuild it with the fetch script.
- `status.json` is the machine-readable result of the last fetch run;
  `docs/data-status.md` is the readable version.

```sh
python3 -m venv .venv && .venv/bin/pip install -r scripts/download/requirements.txt
.venv/bin/python scripts/download/fetch.py                  # all free sources
.venv/bin/python scripts/download/fetch.py --only wdi vdem  # a few
.venv/bin/python scripts/download/fetch.py --include-large  # also multi-GB (WID, BACI, GADM)
```

Sources with `method: manual` need an account, a licence or a paid plan; the
status report lists the sign-up page for each.
