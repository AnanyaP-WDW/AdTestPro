# Contributing

Issues, bug reports, docs improvements, and pull requests are welcome! Read the full contributor guidelines in [`CONTRIBUTING.md`](https://github.com/AnanyaP-WDW/AdTestPro/blob/main/CONTRIBUTING.md) and our [`CODE_OF_CONDUCT.md`](https://github.com/AnanyaP-WDW/AdTestPro/blob/main/CODE_OF_CONDUCT.md).

## Local development & checks

```bash
# Offline test suite (zero network access required)
venv/bin/python -m pytest tests/ -q

# Byte-compile application package
venv/bin/python -m compileall -q app/

# Verify bit-identical cached benchmark replay
venv/bin/python benchmarks/evaluate.py replay-cached
```

## Previewing docs locally

Install docs-only dependencies (kept out of production `requirements.txt`):

```bash
venv/bin/pip install -r requirements-docs.txt
venv/bin/mkdocs serve           # live preview on http://127.0.0.1:8000
venv/bin/mkdocs build --strict  # CI check: fails on broken links or missing images
```

## Ground rules

- **Keep the honest-label tone**: never claim guaranteed CTR, sales lift, ROAS, or replacement of human research.
- **Ship offline tests with every behavior change** (including `tests/test_docs.py` when adding/editing tooltips or routes).
- **Never commit secrets or real `data/` files** (`settings.local.json`, `adtestpro.db`, `.env`).
- **Keep docs in sync with code**: edit tooltips, rubric anchors, routes, and docs inside the same PR.
