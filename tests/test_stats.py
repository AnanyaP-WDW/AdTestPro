"""Unit tests for pure-Python statistical validation engine (app/core/stats.py)."""

import pytest

from app.core.stats import (
    compute_ab_verdict,
    exact_sign_test,
    exact_wilcoxon_signed_rank,
    holm_bonferroni,
    paired_bootstrap_ci,
    wilson_ci,
)


def test_exact_sign_test_matches_exact_binomial_values():
    assert exact_sign_test(0, 0) == 1.0
    assert exact_sign_test(6, 6) == 1.0
    # 10 vs 2: 2 * (C(12,0)+C(12,1)+C(12,2)) / 2^12 = 2 * 79 / 4096 = 0.038574
    assert exact_sign_test(2, 10) == pytest.approx(0.038574, abs=1e-5)
    assert exact_sign_test(10, 2) == pytest.approx(0.038574, abs=1e-5)
    # 12 vs 0: 2 / 4096 = 0.000488
    assert exact_sign_test(0, 12) == pytest.approx(0.000488, abs=1e-5)


def test_wilson_ci_bounds():
    lo, hi = wilson_ci(9, 12)
    assert 0.45 < lo < 0.75 < hi < 0.95
    assert wilson_ci(0, 0) == (0.0, 1.0)


def test_exact_wilcoxon_signed_rank_no_ties_and_with_ties():
    # All 6 positive distinct diffs -> W+ = 21, exact p = 2 / 2^6 = 0.03125, r = 1.0
    w, p, r = exact_wilcoxon_signed_rank([1, 2, 3, 4, 5, 6])
    assert w == 21.0
    assert p == pytest.approx(0.03125, abs=1e-5)
    assert r == 1.0

    # Symmetric diffs -> p = 1.0, r = 0.0
    w2, p2, r2 = exact_wilcoxon_signed_rank([-2, -1, 0, 1, 2])
    assert p2 == 1.0
    assert r2 == 0.0

    # All ties (+1 across 10 personas) -> exact p = 2 / 2^10 = 0.001953, r = 1.0
    w3, p3, r3 = exact_wilcoxon_signed_rank([1] * 10)
    assert p3 == pytest.approx(2 / 1024, abs=1e-5)
    assert r3 == 1.0

    # All zeros -> p = 1.0
    assert exact_wilcoxon_signed_rank([0, 0, 0]) == (0.0, 1.0, 0.0)

    # Max panel size n=25 runs exact DP cleanly
    w25, p25, r25 = exact_wilcoxon_signed_rank([1] * 25)
    assert p25 < 0.0001 and r25 == 1.0


def test_holm_bonferroni_step_down_and_none_preservation():
    adj = holm_bonferroni([0.01, None, 0.04, 0.03])
    # Sorted non-None: 0.01 (*3 = 0.03), 0.03 (*2 = 0.06), 0.04 (*1 = 0.04 -> max(0.06,0.04)=0.06)
    assert adj[0] == pytest.approx(0.03, abs=1e-6)
    assert adj[1] is None
    assert adj[2] == pytest.approx(0.06, abs=1e-6)
    assert adj[3] == pytest.approx(0.06, abs=1e-6)


def test_paired_bootstrap_ci_is_deterministic_and_handles_constant():
    ci1 = paired_bootstrap_ci([0.5, 1.0, 1.5, 0.0, 1.0, 0.5], seed="ab-123")
    ci2 = paired_bootstrap_ci([0.5, 1.0, 1.5, 0.0, 1.0, 0.5], seed="ab-123")
    assert ci1 == ci2
    assert 0.0 <= ci1[0] < ci1[1] <= 1.5
    assert paired_bootstrap_ci([1.0, 1.0, 1.0]) == (1.0, 1.0)
    assert paired_bootstrap_ci([]) == (0.0, 0.0)


def test_compute_ab_verdict_tiers_and_guards():
    # High confidence clear leader
    v, w, tier, lp = compute_ab_verdict(
        panel_size=12, wins_a=1, wins_b=10, sign_test_p=0.0117,
        position_consistency_rate=0.92, composite_delta=0.65,
        composite_wilcoxon_p=0.008, any_holm_significant=True, holm_winners=["B"],
    )
    assert (v, w, tier, lp) == ("clear_leader", "B", "high", False)

    # Low position consistency (<60%) forces inconclusive
    v2, w2, tier2, _ = compute_ab_verdict(
        panel_size=12, wins_a=1, wins_b=5, sign_test_p=0.218,
        position_consistency_rate=0.50, composite_delta=0.1,
        composite_wilcoxon_p=0.5, any_holm_significant=False, holm_winners=[],
    )
    assert (v2, w2, tier2) == ("inconclusive", "tie", "low")

    # Small panel (n=6) caps confidence at low + sets low_power_warning
    v3, w3, tier3, lp3 = compute_ab_verdict(
        panel_size=6, wins_a=0, wins_b=6, sign_test_p=0.03125,
        position_consistency_rate=1.0, composite_delta=0.8,
        composite_wilcoxon_p=0.03125, any_holm_significant=True, holm_winners=["B"],
    )
    assert v3 == "directional_lean" and w3 == "B" and tier3 == "low" and lp3 is True
