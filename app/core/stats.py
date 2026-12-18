"""Exact small-sample paired non-parametric statistics (stdlib only, zero scipy).

Designed for AdTestPro's synthetic A/B coverage panels (n = 1..25):
- Exact two-sided Binomial Sign Test for head-to-head preferences (math.comb).
- Wilson score 95% confidence interval for preference share.
- Exact Wilcoxon Signed-Rank Test via subset-sum DP over doubled mid-ranks
  (exact for n <= 25 with zero Monte Carlo variance; handles ties and zeros).
- Holm-Bonferroni step-down FWER correction across multiple rubrics.
- Deterministic paired bootstrap 95% CI on mean paired differences.
- Screening verdict & confidence tier aligned with SimAB + Zheng et al. (2023).
"""

from __future__ import annotations

import hashlib
import math
import random
from typing import Optional, Sequence

ALPHA = 0.05
MIN_POWER_N = 8
MIN_CONSISTENCY_HIGH = 0.70
MIN_CONSISTENCY_VALID = 0.60


def exact_sign_test(wins_a: int, wins_b: int) -> float:
    """Exact two-sided Binomial test under H0: P(B beats A) = 0.5 on decisive pairs."""
    n = wins_a + wins_b
    if n <= 0:
        return 1.0
    k = min(wins_a, wins_b)
    # Sum lower tail P(X <= k) and double for two-sided p-value (capped at 1.0).
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, round(2.0 * tail, 6))


def wilson_ci(successes: int, total: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score 95% confidence interval for a binomial proportion."""
    if total <= 0:
        return (0.0, 1.0)
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def _doubled_midranks(abs_vals: Sequence[float]) -> list[int]:
    """Assign exact doubled mid-ranks (integers) so tie averages stay exact integers."""
    indexed = sorted(enumerate(abs_vals), key=lambda kv: kv[1])
    out = [0] * len(abs_vals)
    i = 0
    n = len(indexed)
    while i < n:
        j = i
        while j + 1 < n and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        # Standard 1-based ranks span (i+1)..(j+1); average * 2 = (i + 1) + (j + 1).
        doubled = (i + 1) + (j + 1)
        for k in range(i, j + 1):
            out[indexed[k][0]] = doubled
        i = j + 1
    return out


def exact_wilcoxon_signed_rank(diffs: Sequence[float]) -> tuple[float, float, float]:
    """Exact two-sided Wilcoxon signed-rank test via integer subset-sum DP.

    Returns (w_plus, p_two_sided, rank_biserial_r) where:
    - diffs are paired (B_i - A_i); exact zero differences are dropped (standard Wilcoxon).
    - rank_biserial_r in [-1, 1]: positive favors B, negative favors A.
    """
    nz = [float(d) for d in diffs if d != 0]
    m = len(nz)
    if m == 0:
        return (0.0, 1.0, 0.0)

    abs_vals = [abs(d) for d in nz]
    weights = _doubled_midranks(abs_vals)  # exact ints; sum <= m*(m+1) <= 650 for m <= 25
    total_w = sum(weights)
    obs_plus = sum(w for d, w in zip(nz, weights) if d > 0)
    obs_minus = total_w - obs_plus
    w_plus = obs_plus / 2.0
    r_rb = round((obs_plus - obs_minus) / total_w, 4) if total_w else 0.0

    # Exact null distribution of W+ over all 2^m sign assignments via 0/1 knapsack DP.
    dp = [0] * (total_w + 1)
    dp[0] = 1
    for w in weights:
        for s in range(total_w, w - 1, -1):
            dp[s] += dp[s - w]

    # Two-sided exact p-value: probability of |W+ - total/2| >= |obs_plus - total/2|.
    dist_obs = abs(2 * obs_plus - total_w)
    extreme = sum(cnt for s, cnt in enumerate(dp) if abs(2 * s - total_w) >= dist_obs)
    p_val = min(1.0, round(extreme / (2 ** m), 6))
    return (round(w_plus, 2), p_val, r_rb)


def holm_bonferroni(p_values: Sequence[Optional[float]]) -> list[Optional[float]]:
    """Holm-Bonferroni step-down adjusted p-values (preserves None positions)."""
    valid = [(idx, float(p)) for idx, p in enumerate(p_values) if p is not None]
    out: list[Optional[float]] = [None] * len(p_values)
    m = len(valid)
    if m == 0:
        return out
    valid.sort(key=lambda kv: kv[1])
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(valid):
        adj = min(1.0, p * (m - rank))
        running_max = max(running_max, adj)
        out[orig_idx] = round(running_max, 6)
    return out


def paired_bootstrap_ci(
    diffs: Sequence[float],
    *,
    seed: str = "adtestpro",
    n_resamples: int = 2000,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Deterministic percentile paired bootstrap CI on mean(diffs)."""
    vals = [float(d) for d in diffs]
    n = len(vals)
    if n == 0:
        return (0.0, 0.0)
    if n == 1 or all(v == vals[0] for v in vals):
        v = round(vals[0], 4)
        return (v, v)

    seed_int = int.from_bytes(hashlib.sha256(seed.encode("utf-8")).digest()[:8], "big")
    rng = random.Random(seed_int)
    means = []
    for _ in range(n_resamples):
        sample_sum = 0.0
        for _ in range(n):
            sample_sum += vals[rng.randrange(n)]
        means.append(sample_sum / n)
    means.sort()
    lo_idx = max(0, int(math.floor((alpha / 2.0) * n_resamples)))
    hi_idx = min(n_resamples - 1, int(math.ceil((1.0 - alpha / 2.0) * n_resamples)) - 1)
    return (round(means[lo_idx], 4), round(means[hi_idx], 4))


def compute_ab_verdict(
    *,
    panel_size: int,
    wins_a: int,
    wins_b: int,
    sign_test_p: float,
    position_consistency_rate: float,
    composite_delta: Optional[float],
    composite_wilcoxon_p: Optional[float],
    any_holm_significant: bool,
    holm_winners: Sequence[str],
) -> tuple[str, str, str, bool]:
    """Deterministic screening verdict calibrated to SimAB + Zheng et al.

    Returns (verdict, winner, confidence_tier, low_power_warning).
    - verdict: 'clear_leader' | 'directional_lean' | 'inconclusive'
    - winner: 'A' | 'B' | 'tie'
    - confidence_tier: 'high' | 'moderate' | 'low'
    """
    low_power = panel_size < MIN_POWER_N
    decisive = wins_a + wins_b
    choice_winner = "B" if wins_b > wins_a else ("A" if wins_a > wins_b else "tie")
    choice_share = (max(wins_a, wins_b) / decisive) if decisive else 0.5

    # Severe position instability invalidates pairwise reliability.
    if position_consistency_rate < MIN_CONSISTENCY_VALID and not any_holm_significant:
        return ("inconclusive", "tie", "low", low_power)

    # Check whether composite pointwise delta agrees with (or at least doesn't oppose) pairwise choice.
    delta_agrees = (
        composite_delta is None
        or abs(composite_delta) < 0.05
        or (choice_winner == "B" and composite_delta > 0)
        or (choice_winner == "A" and composite_delta < 0)
    )

    # High confidence: sufficient panel, significant pairwise preference, stable order,
    # and pointwise scores don't contradict the head-to-head winner.
    if (
        not low_power
        and choice_winner != "tie"
        and sign_test_p < ALPHA
        and position_consistency_rate >= MIN_CONSISTENCY_HIGH
        and delta_agrees
    ):
        return ("clear_leader", choice_winner, "high", low_power)

    # Moderate confidence: clear directional majority (>=60% decisive) or Holm-significant rubric lift.
    if choice_winner != "tie" and decisive >= 3 and (
        choice_share >= 0.60
        or (composite_wilcoxon_p is not None and composite_wilcoxon_p < ALPHA and delta_agrees)
        or (any_holm_significant and choice_winner in holm_winners)
    ):
        tier = "low" if low_power else "moderate"
        return ("directional_lean", choice_winner, tier, low_power)

    # Pointwise-only signal when pairwise is tied: lean toward unanimous Holm dimension winner.
    uniq_holm = {w for w in holm_winners if w in ("A", "B")}
    if len(uniq_holm) == 1:
        w = next(iter(uniq_holm))
        return ("directional_lean", w, "low" if low_power else "moderate", low_power)

    return ("inconclusive", "tie", "low", low_power)
