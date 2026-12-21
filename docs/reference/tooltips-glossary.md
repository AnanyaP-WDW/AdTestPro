# Tooltips & Rubric Glossary

This page catalogs **every tooltip, rubric anchor, leak diagnostic, and status badge** in AdTestPro verbatim, so marketers, founders, and designers can look up any label or metric in one searchable place.

!!! note "Zero-drift guarantee"
    Automated tests (`tests/test_docs.py`) verify that every tooltip key in `QUESTION_TOOLTIPS`, `AB_STAT_TOOLTIPS`, and every rubric ID in `QUESTIONS` stays documented on this page.

---

## Flash Poll Report Tooltips

Every `ⓘ` tooltip rendered in `app/templates/_report_sections.html` (web-only; omitted in PDF exports):

| Report element | Exact tooltip text |
|---|---|
| **Scale 1–5** | Anchored 1 (weakest) to 5 (strongest) rubric ratings — compare dimensions and creative variants rather than obsessing over small decimal differences. |
| **Panel *N* personas** | Structured coverage panel spanning your audience pain points, interests, price sensitivity, and skeptical-to-receptive stances. |
| **Rating cells** | Total persona × dimension ratings collected. Missing or NEI means the creative lacked enough visible detail to judge. |
| **Overall mean** | Unweighted average across rated dimensions — treat as a directional compass when comparing variants, not a pass/fail grade. |
| **Run context** | The exact creative, campaign objective, and audience brief this screening was grounded in. |
| **At a glance** | Your 15-second diagnostic brief: where the ad loses buyers, what already works, and how split the audience is. |
| **Primary friction** | Lowest-scoring dimension — usually your highest-leverage edit before spending ad budget. |
| **Strongest lever** | Highest-scoring dimension — preserve this hook, visual, or message when iterating on the creative. |
| **Audience spread** | Score gap between receptive and skeptical buyers. A wide gap usually points to a proof gap rather than a hook problem. |
| **Panel compass (mean)** | Unweighted average across rated dimensions. Best used to compare Variant A vs. Variant B, not as a standalone grade. |
| **Audience fit & friction** | Breaks down frozen panel ratings by buyer type so you can see who this creative resonates with and who bounces. |
| **Directional readout** | Deterministic plain-English diagnosis of the main creative leak and best vs. worst-fitting buyer slice. |
| **Probe target CTA** | Ask the panel participant directed questions — find out why they scored low or test a headline tweak while original scores stay frozen. |
| **Mean score by buyer slice** | Average rating grouped by stance, price sensitivity, pain point, and interest. Amber bars (<3.0) flag segments that bounce. |
| **Message & information leaks** | Essential details (brand, price, offer, CTA) that were unreadable or missing in the creative, forcing buyers to guess. |
| **Top objections & proof gaps** | Recurring doubts and missing evidence cited by hesitant buyers. Click any persona ID to ask them directed follow-up questions. |
| **Visual summary** | Four visual lenses on the exact same frozen panel ratings: average scores, distribution shapes, per-persona heatmap, and dimension profile. |
| **Recommended next actions** | Concrete copy, proof, and layout changes linked directly to visible ad elements and panel objections. |
| **Dimension scores** | Per-rubric statistics computed in pure Python: mean, median, standard deviation (SD = spread of opinions), and rating counts. |
| **Audience themes** | Recurring reasons behind the scores. Minority objections are preserved separately instead of averaged away; click any persona ID to probe them. |
| **Sentiment mix** | Count of synthesized themes grouped by positive, negative, mixed, or minority buyer reactions. |
| **Structured extraction** | Verifiable facts visible in the creative (text, brand, price, CTA) separated from subjective AI reads. Missing items stay unknown. |
| **Observation confidence** | How clearly the vision model could read each visible element in your creative. Low confidence often signals cluttered text or low contrast. |
| **Coverage panel** | How the synthetic panel was balanced across stances, familiarity, and price sensitivity. Open any persona to read their context or probe them with directed questions. |
| **Methodology & run receipt** | How this Flash Poll was run, which models scored the panel, and the full audit receipt (tokens, latency, estimated cost, and code revision). |

---

## Rubric Dimensions & 1–5 Behavioral Anchors

AdTestPro provides a bank of **10 anchored rubrics** (users pick 1–5 per run). Every tooltip matches `QUESTION_TOOLTIPS` in `app/report/view.py`; every 1–5 behavioral anchor matches `QUESTIONS` in `app/core/pipeline.py`.

| Rubric (`question_id`) | Prompt question | End-user tooltip |
|---|---|---|
| **Attention** (`attention`) | How much does this ad grab your attention? | Stopping power: does the creative earn the first glance in a crowded feed? |
| **Clarity** (`clarity`) | How clear is the ad's message? | Comprehension: can a buyer grasp what is offered and why it matters in seconds? |
| **Relevance** (`relevance`) | How relevant is this ad to your needs? | Audience fit: does this angle match the buyer's real pain points and situation? |
| **Credibility** (`credibility`) | How believable is this ad? | Trust & proof: do the claims feel believable, or do skeptics want evidence? |
| **Action intent** (`action_intent`) | How likely are you to act on this ad? | Next-step clarity: is the offer and CTA compelling? Directional signal — not real conversion rate. |
| **Brand salience** (`brand_salience`) | How clearly does this ad tell you which brand is advertising? | Brand attribution: is it obvious which brand is advertising without squinting? |
| **Distinctiveness** (`distinctiveness`) | How different does this ad feel from other ads in this category? | Differentiation: does this stand out from generic competitors in the category? |
| **Emotional response** (`emotional_response`) | How does this ad make you feel? | Felt impact: does the creative spark genuine curiosity, relief, or desire? |
| **Memorability** (`memorability`) | How memorable is this ad? | Recall: will a buyer still remember the core hook tomorrow? |
| **Information sufficiency** (`information_sufficiency`) | Does the ad give you enough information to decide whether it is for you? | Decision readiness: does the ad give enough detail (offer, fit, price) to judge if it's for them? |

### Exact 1–5 anchor definitions

| Rubric | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| `attention` | Ignores it entirely | Glances briefly | Pauses to look | Clearly drawn in | Impossible to ignore |
| `clarity` | Incomprehensible | Mostly confusing | Partly clear | Mostly clear | Immediately obvious |
| `relevance` | Not relevant at all | Slightly relevant | Somewhat relevant | Quite relevant | Exactly what I need |
| `credibility` | Not believable at all | Mostly doubtful | Partly believable | Mostly believable | Completely trustworthy |
| `action_intent` | Definitely will not act | Unlikely to act | Might act | Likely to act | Definitely will act |
| `brand_salience` | No idea which brand | Vague sense of the brand | Brand is recognizable | Brand is clear | Brand is unmistakable |
| `distinctiveness` | Just like every other ad | Mostly familiar | Somewhat different | Clearly different | Unlike anything else in the category |
| `emotional_response` | Very negative | Somewhat negative | Neutral | Somewhat positive | Very positive |
| `memorability` | I would forget it immediately | Mostly forgettable | I might remember it | I would likely remember it | I would remember it tomorrow |
| `information_sufficiency` | Not nearly enough | Missing key details | Partly enough | Mostly enough | Everything I need |

All 10 rubrics allow **`not_enough_information: true`** (NEI) with `rating: null` when the creative omits the required evidence.

---

## A/B Test Statistical Tooltips

Every tooltip rendered on Synthetic A/B Test reports (`AB_STAT_TOOLTIPS` in `app/report/ab_view.py`), rewritten in plain marketer-friendly language alongside the exact underlying method:

| Metric (`key`) | Plain-English tooltip (exact app text) | Underlying method |
|---|---|---|
| **Verdict** (`verdict`) | Quick read on whether one creative reliably outperformed the other across this panel. Combines head-to-head picks, score lift, and order-stability checks — use it to pick which variant to test live next, not as a guarantee of live CTR or ROAS. | Deterministic rule combining `n ≥ 8`, Sign test `p < 0.05`, swap consistency `≥ 70%`, and composite delta sign agreement. |
| **Head-to-head preference** (`head_to_head`) | How many personas preferred B vs. A when shown both ads side by side with blind labels ('Option 1' vs 'Option 2'). Anyone who changed their mind when the order flipped counts as a tie. | Dual-pass position-swapped comparison `(A,B)` + `(B,A)` (or counterbalanced single-pass). |
| **Sign test** (`sign_test`) | Chance that this win split happened by luck like a coin flip. Below 0.05 means the preference is strong enough to trust; above 0.05 means the panel could just be noisy. | Exact two-sided Binomial test on decisive pairs (`math.comb`). |
| **B share 95% CI** (`wilson_ci`) | Plausible 95% range for B's true win share among personas who picked a winner. If the whole range sits above 50%, B consistently leads; if it straddles 50%, the race is still close. | Wilson score interval (`z = 1.959964`). |
| **Position consistency** (`position_consistency`) | Percentage of personas that kept the same winner even after we swapped which ad appeared first. Above 70% = reliable signal; below 70% = the ads felt too close to tell apart. | `(N − flipped_ties) / N`. Below `60%` forces `inconclusive` unless a Holm rubric separates them. |
| **Composite lift (B − A)** (`composite_delta`) | Average overall score jump from A to B across all tested dimensions (1–5 scale). Positive (+0.40) means B scored higher; negative (−0.40) means A scored higher; near 0 means parity. | Mean of per-persona mean deltas over commonly rated rubrics. |
| **Δ (B − A)** (`paired_delta`) | Average score difference (B minus A) from the exact same personas. Positive favors B, negative favors A — roughly ±0.3 is noticeable, ±0.7+ is a strong creative win. | Within-subject arithmetic mean of `B_iq − A_iq`. |
| **95% CI** (`bootstrap_ci`) | Likely low-to-high range for the true score lift (95% range). If both numbers are positive (e.g. +0.30 to +1.10), B reliably beats A; if the range crosses 0, the gap could be noise. | Deterministic SHA-256 seeded paired bootstrap (2,000 resamples). |
| **Wilcoxon p** (`wilcoxon_p`) | Chance that this single dimension's score gap is random noise. Below 0.05 = solid gap on its own (check Holm p next to see if it survives testing multiple dimensions). | Exact two-sided Wilcoxon signed-rank test via 0/1 integer subset-sum DP. |
| **Holm p** (`holm_p`) | Stricter false-alarm filter when testing several metrics at once so one lucky score doesn't fool you. Below 0.05 (marked with *) = a genuine win you can act on. | Holm-Bonferroni step-down adjusted p-value (`α = 0.05`). |
| **Effect r** (`effect_r`) | How big and one-sided the gap is, from −1 to +1. Closer to +1 means almost everyone scored B higher; closer to −1 means almost everyone preferred A; near 0 means mixed opinions (0.50+ is a strong effect). | Rank-biserial correlation `(W+ − W−) / (W+ + W−)`. |
| **Segment split breakdown** (`segment_split`) | Breaks wins and score lift down by buyer group (skeptics vs. fans, pain points, price sensitivity). Spots when Variant A wins one audience slice while Variant B wins another. | Grouped head-to-head counts + mean paired delta across 5 buyer attributes. |
| **Per-persona paired choices / Probe** (`probe_ab`) | Ask any panel participant why they chose A or B, or test a hybrid 'Variant C' idea. Replies stay grounded in both ads — original scores and choices never change. | Bounded 5-turn A/B probe pinned to both extractions and frozen choices. |

---

## Bounded Diagnostic Probe Tooltips

| Surface | Exact tooltip / hover text |
|---|---|
| **Flash Poll drawer eyebrow** (`results.html`) | Ask the panel participant directed questions. Replies stay anchored to their objections and the extracted ad — original scores remain frozen. |
| **A/B drawer eyebrow** (`ab_results.html`) | Ask the panel participant directed questions about Variant A vs Variant B. Replies stay anchored to both extractions and their stated objections — all scores and choices remain frozen. |
| **Flash Poll: Biggest blocker?** | Find the single biggest friction stopping this buyer from clicking |
| **Flash Poll: Least believable claim?** | Pinpoint which claim in the creative triggered skepticism |
| **Flash Poll: Missing proof?** | Discover what proof cue (reviews, numbers, guarantee) is missing |
| **Flash Poll: Test a headline rewrite…** | Pre-fill a headline test to see if a rewrite eases this buyer's concern |
| **A/B: Decisive difference?** | Pinpoint the decisive difference that drove this buyer's head-to-head pick |
| **A/B: What did the other do better?** | Discover elements from the losing creative worth keeping in Variant C |
| **A/B: Test hybrid Variant C** | Test whether combining A's hook with B's proof resolves this buyer's remaining skepticism |
| **A/B: Test custom Variant C…** | Pre-fill a custom headline or offer test for this buyer |

---

## Creative Leak Reads (`_LEAK_READS`)

When Flash Poll identifies the lowest-scoring dimension, the **Directional readout** maps it deterministically to one of these diagnostic categories (`app/report/view.py`):

| Weakest dimension | Leak label | Diagnostic readout |
|---|---|---|
| `relevance` | **Angle mismatch** | The panel understands the ad but doesn't see it as for them — revisit which pain point or audience the creative leads with. |
| `credibility` | **Proof gap** | The message lands but isn't believed — add concrete proof (numbers, reviews, guarantees) near the main claim. |
| `information_sufficiency` | **Proof gap** | Buyers can't tell whether it's for them — surface the missing detail (price, who it's for, how it works). |
| `clarity` | **Message leak** | The core message is not landing — simplify the headline and make the offer readable at a glance. |
| `attention` | **Stopping-power leak** | The creative doesn't earn the glance — sharpen the hook or visual contrast. |
| `brand_salience` | **Brand leak** | Buyers may not remember who advertised — make the brand visible earlier. |
| `distinctiveness` | **Sameness leak** | It reads like the category — lead with what only this product does. |
| `memorability` | **Recall leak** | Little sticks after viewing — anchor one memorable idea. |
| `emotional_response` | **Emotional flatness** | The ad informs but doesn't move — connect the benefit to a felt moment. |
| `action_intent` | **Next-step gap** | The next step isn't compelling or clear — tighten the CTA and offer. (Measures next-step clarity, not purchase conversion.) |

---

## Terminal Status Badges (`STATUS_LABELS`)

| Internal status | UI badge | Tone | Meaning |
|---|---|---|---|
| `complete` | Complete | <span class="atp-badge atp-badge--ok">ok</span> | All stages completed with no warnings. |
| `complete_with_warnings` | Complete — with warnings | <span class="atp-badge atp-badge--warn">warn</span> | Report completed, but check collapsible warnings (e.g., low power, salvage note, critic note, or single-family pool). |
| `complete_high_disagreement` | Complete — high disagreement | <span class="atp-badge atp-badge--warn">warn</span> | Flash Poll panel polarized (`stdev > 1.0` or `range ≥ 3`) or A/B verdict `inconclusive`. Inspect minority views / segment splits. |
| `insufficient_evidence` | Insufficient evidence | <span class="atp-badge atp-badge--warn">warn</span> | Fewer than 50% of expected persona × question cells returned valid answers. |
| `persona_invalid` | Brief rejected | <span class="atp-badge atp-badge--danger">danger</span> | Brief failed validation or persona hard constraints failed after 1 repair attempt. |
| `extraction_invalid` | Ad could not be analyzed | <span class="atp-badge atp-badge--danger">danger</span> | Creative failed MIME/size/pixel verification or vision extraction failed. |
| `budget_exhausted` | Time budget exceeded | <span class="atp-badge atp-badge--danger">danger</span> | Run hit `ADTESTPRO_PIPELINE_TIMEOUT_S` or provider budget error. |
| `pipeline_error` | Run failed | <span class="atp-badge atp-badge--danger">danger</span> | Unrecovered provider error during execution. |
