# Statistical Engine Deep Dive

AdTestPro's A/B statistical validation lives entirely in **[`app/core/stats.py`](https://github.com/AnanyaP-WDW/AdTestPro/blob/main/app/core/stats.py)** using **Python stdlib only** — zero `scipy`, zero `numpy`, zero Monte Carlo drift on exact tests.

Every metric is computed **deterministically before synthesis runs**, serialized to JSON, and asserted bit-identical after `synthesize_ab` and `critic_ab` finish.

## Why non-parametric exact tests?

Synthetic coverage panels run **`n = 1..25` personas** on **1–5 anchored Likert scales**. Parametric `t`-tests fail here because:

1. Small discrete Likert ratings are rarely normally distributed (especially when skeptical vs. receptive buyers polarize).
2. Testing up to 5 dimensions simultaneously inflates false positives (family-wise error rate climbs to `1 − 0.95⁵ ≈ 22.6%` without correction).
3. Exact non-parametric tests require **no normality assumption** and execute in **< 0.2 ms** for `n ≤ 25`.

---

## 1. Exact Two-Sided Binomial Sign Test (`exact_sign_test`)

Tests head-to-head decisive preference counts (`W_A` vs. `W_B`, excluding ties and position-flipped ties) under `H₀: P(B beats A) = 0.5`:

```text
n_dec = W_A + W_B
k     = min(W_A, W_B)
tail  = Σ_{i=0..k} C(n_dec, i) / 2^(n_dec)
p     = min(1.0, 2 × tail)
```

**Worked example (`W_B = 10`, `W_A = 2`, `n_dec = 12`):**

```text
C(12, 0) + C(12, 1) + C(12, 2) = 1 + 12 + 66 = 79
tail = 79 / 4096 = 0.019287
p    = 2 × 0.019287 = 0.038574  (< 0.05 → significant)
```

When `n_dec = 0`, returns `p = 1.0`.

---

## 2. Wilson Score 95% CI (`wilson_ci`)

Estimates a plausible 95% interval for Creative B's decisive preference share `p̂ = W_B / n_dec` using `z = 1.959964` (more accurate than Wald `p̂ ± z√(p̂(1−p̂)/n)` when `n` is small or `p̂` approaches `0` or `1`):

```text
denom  = 1 + z² / n
center = (p̂ + z² / (2n)) / denom
half   = (z × √((p̂(1 − p̂) + z² / (4n)) / n)) / denom
CI_95  = [max(0, center − half), min(1, center + half)]
```

**Worked example (`W_B = 12`, `W_A = 0`):** gives **`[0.7575, 1.0000]`** (rendered as **`76–100%`**) — honestly refusing to pretend a 12–0 panel guarantees 100% preference in the wild!

---

## 3. Exact Wilcoxon Signed-Rank Test (`exact_wilcoxon_signed_rank`)

Evaluates paired rubric differences `D_i = B_i − A_i` across the exact same personas:

1. Drop exact zero differences (`D_i = 0`), leaving `m` non-zero pairs.
2. Rank `|D_i|` using **doubled integer mid-ranks** so tied averages remain exact integers (e.g., two items tied for ranks `1` and `2` each receive doubled rank `1 + 2 = 3`, representing `1.5` exactly with zero floating-point rounding error).
3. Sum weights for positive differences: `total_w = Σ w_i` (at most `m(m+1) ≤ 650` for `m ≤ 25`), `obs_plus = Σ_{D_i > 0} w_i`.
4. Compute the **exact null distribution** of `W+` over all `2^m` sign assignments via a 0/1 knapsack dynamic programming array (`dp[0..total_w]`):

```python
dp = [0] * (total_w + 1)
dp[0] = 1
for w in weights:
    for s in range(total_w, w - 1, -1):
        dp[s] += dp[s - w]
```

5. Two-sided exact p-value:

```text
dist_obs = |2 × obs_plus − total_w|
extreme  = Σ dp[s] where |2 × s − total_w| ≥ dist_obs
p        = min(1.0, extreme / 2^m)
```

Also returns **rank-biserial correlation `r`**:

```text
r_rb = (obs_plus − obs_minus) / total_w   ∈ [−1, +1]
```

| `\|r_rb\|` range | Heuristic strength |
|---|---|
| `0.00 – 0.09` | Negligible |
| `0.10 – 0.29` | Small |
| `0.30 – 0.49` | Moderate |
| `0.50 – 1.00` | Large / strong (positive favors B, negative favors A) |

---

## 4. Holm-Bonferroni Step-Down Correction (`holm_bonferroni`)

Controls the **Family-Wise Error Rate (FWER ≤ 0.05)** when testing `m` rubrics (up to 5) simultaneously. Less conservative than plain Bonferroni while guaranteeing the probability of *any* false positive stays `≤ α`.

Algorithm:
1. Sort valid p-values ascending: `p_(0) ≤ p_(1) ≤ … ≤ p_(m−1)`.
2. Adjust each: `adj_k = min(1.0, p_(k) × (m − k))`.
3. Enforce monotonicity with a running maximum (`p_holm[k] = max(running_max, adj_k)`).
4. `None` entries stay `None` in their original positions.

**Worked 4-dimension example:**

| Dimension | Raw `Wilcoxon p` | Rank `k` | Multiplier `(m − k)` | Adjusted `p_holm` | Significant (`< 0.05`)? |
|---|---|---|---|---|---|
| `credibility` | `0.001` | `0` | `× 4` | `0.004` | **Yes (`*`)** |
| `relevance` | `0.008` | `1` | `× 3` | `0.024` | **Yes (`*`)** |
| `clarity` | `0.030` | `2` | `× 2` | `0.060` | No |
| `attention` | `0.420` | `3` | `× 1` | `0.420` | No |

---

## 5. Deterministic Paired Bootstrap 95% CI (`paired_bootstrap_ci`)

Draws `n_resamples = 2000` bootstrap samples with replacement from the paired differences `D = [D_1, …, D_n]`, seeded deterministically from `SHA-256("{evaluation_id}:{dimension}")[:8]`. Takes percentile indices at `2.5%` and `97.5%`.

Because the RNG seed derives solely from `evaluation_id` + dimension ID, re-opening or replaying an evaluation produces **bit-identical confidence intervals every time**.

---

## 6. Deterministic Screening Verdict (`compute_ab_verdict`)

Constants (`app/core/stats.py`):

- `ALPHA = 0.05`
- `MIN_POWER_N = 8` (below 8 personas sets `low_power_warning = True`)
- `MIN_CONSISTENCY_HIGH = 0.70` (70% order consistency required for `clear_leader`)
- `MIN_CONSISTENCY_VALID = 0.60` (below 60% without a Holm-significant rubric forces `inconclusive`)

| Condition | Verdict | Winner | Confidence tier |
|---|---|---|---|
| `consistency < 0.60` AND no Holm-significant rubric | `inconclusive` | `tie` | `low` |
| `n ≥ 8` AND decisive winner AND `sign_test_p < 0.05` AND `consistency ≥ 0.70` AND composite delta does not oppose choice (`\|Δ\| < 0.05` or matching sign) | `clear_leader` | `A` or `B` | `high` |
| Decisive winner with `decisive ≥ 3` AND (`win share ≥ 60%` OR composite Wilcoxon `p < 0.05` with matching sign OR matching Holm-significant rubric) | `directional_lean` | `A` or `B` | `moderate` (`low` if `n < 8`) |
| Pairwise tied, but unanimous single-sided Holm-significant dimension winner | `directional_lean` | `A` or `B` | `moderate` (`low` if `n < 8`) |
| Everything else | `inconclusive` | `tie` | `low` |
