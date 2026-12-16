## Summary

<!-- Describe what this PR changes and why. Link any related issue with `Closes #123`. -->

## Verification

- [ ] `python -m pytest tests/ -q` passes offline
- [ ] `python -m compileall -q app/` succeeds
- [ ] `python benchmarks/evaluate.py replay-cached` passes
- [ ] Documentation / `CHANGELOG.md` updated if user-facing behavior changed
- [ ] No secrets, `.env`, `settings.local.json`, or `adtestpro.db` committed
- [ ] Copy keeps AdTestPro's honest-label tone (no inflated CTR/sales/causal-lift claims)
