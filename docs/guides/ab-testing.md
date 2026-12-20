# Synthetic A/B Testing Guide

**Synthetic A/B Testing** compares two creatives — **Variant A (Control)** vs. **Variant B (Challenger)** — on the **exact same coverage panel** using peer-reviewed debiasing and exact small-sample non-parametric statistics (zero `scipy`, zero `numpy`).

## Why this protocol works

Naive LLM A/B tests fail in three well-documented ways:

| Failure mode | Grounding literature | AdTestPro's fix |
|---|---|---|
| **Between-persona noise** | *SimAB* (Rieder et al., ETH Zurich & Adobe Research, 47 real A/B tests: 67% overall / **83% high-confidence accuracy**) | **Within-subject paired panel**: the exact same `N` personas evaluate **both** Creative A and Creative B. |
| **Pairwise distractor flips** | *Tripathi et al.* (COLM 2025): pure pairwise judges flip ~35% under superficial distractors vs. ~9% for pointwise scoring | **Hybrid Pointwise + Pairwise**: independent 1–5 rubric scoring on A and B *plus* head-to-head choice. |
| **Position & naming bias** | *Zheng et al.* (NeurIPS 2023); *Wang et al.* (ACL 2023/24) | **Blinded dual-pass position swap**: creatives are labelled `"Option 1"` / `"Option 2"` and evaluated in both `(A, B)` and `(B, A)` orders. Order flips become forced ties and lower `position_consistency_rate`. |
| **Vendor-family bias** | AdTestPro multi-model pool (`ADTESTPRO_MODELS`) | **Paired-model invariance**: persona `i` uses the exact same `pool[i % len(pool)]` across A, B, and both pairwise passes — vendor priors cancel inside paired differences `D_i = B_i − A_i`. |

## Running an A/B test

1. Open **A/B test** (`/ab`) or call `POST /api/ab-tests`.
2. Upload **Creative A** (control) and **Creative B** (challenger) with readable labels — or click **Load sample A/B test** to load Northbrew Control vs. Challenger (`sample-ad.jpg` vs. `sample-ad-b.jpg`).
3. Fill the shared audience brief and choose 1–5 rubrics and a panel size (`12–25` recommended; `< 8` triggers a low-power warning).
4. Choose your **Position-swap debiasing** mode:
   - **Dual-pass position swap** *(default, recommended)*: every persona sees `(A, B)` and `(B, A)`. Maximum rigor; surfaces exact `position_consistency_rate`.
   - **Counterbalanced single-pass** *(SimAB fast mode)*: even personas see `(A, B)`, odd personas see `(B, A)`. Halves pairwise LLM calls for quick draft checks.

<figure class="atp-shot">
  <img src="../assets/images/ab-form.png" alt="Synthetic A/B test upload form with Variant A and Variant B side by side">
  <figcaption>A/B test form — side-by-side Creative A and Creative B cards with one-click sample loader.</figcaption>
</figure>

## Live progress

During execution, the **A/B test** nav tab stays highlighted and the progress bar steps monotonically through extraction, Creative A scoring, Creative B scoring, position-swapped pairwise comparison, exact statistical computation, and synthesis.

<figure class="atp-shot">
  <img src="../assets/images/ab-live.png" alt="A/B test live progress view with A/B test nav tab highlighted">
  <figcaption>A/B live status view — tracks progress across both arms and pairwise passes without losing runs if you close the tab.</figcaption>
</figure>

## Pipeline architecture

```mermaid
flowchart TD
    A["Brief + Creative A + Creative B<br/>(/ab or POST /api/ab-tests)"] --> B{"Validate brief, rubrics,<br/>A & B (pure Python)"}
    B --> C["Generate 1 shared coverage panel<br/>(1–25 personas, reused verbatim)"]
    C --> D1["extract_ad(A)"]
    C --> D2["extract_ad(B)"]
    D1 & D2 --> E["Arm 1: Independent Pointwise Scoring<br/>collect_responses(A) & collect_responses(B)<br/>(same pool model per persona i)"]
    D1 & D2 --> F["Arm 2: Blinded Pairwise Choice<br/>Pass 1: (Opt 1=A, Opt 2=B)<br/>Pass 2: (Opt 1=B, Opt 2=A)<br/>(flips → forced tie)"]
    E & F --> G{"app/core/stats.py (FROZEN)<br/>Exact Sign · Wilson CI · Exact Wilcoxon DP<br/>Holm-Bonferroni · Paired Bootstrap CI<br/>Segment splits · Verdict tier"}
    G --> H["synthesize_ab + critic_ab<br/>Why leader won · Steal for Variant C<br/>Segment notes · Next tests"]
    H --> I["SQLite (run_type='ab_test') + Web + PDF + A/B Probe"]

    classDef llm fill:#e8edfb,stroke:#1e4bc8,color:#16181d;
    classDef py fill:#e4f2e9,stroke:#14663c,color:#16181d;
    classDef out fill:#f3ecfb,stroke:#6b3fa0,color:#16181d;
    class C,D1,D2,E,F,H llm;
    class B,G,I py;
    class A,I out;
```

## Reading the A/B report

### Verdict banner, creatives compared & KPIs
The top section pairs the deterministic screening verdict (`clear_leader`, `directional_lean`, or `inconclusive`) with side-by-side creative cards, four statistical KPI cards (each with plain-English tooltips), a decisive win-share bar, and the **diverging paired-delta SVG chart** (`B − A` with 95% bootstrap CI whiskers).

<figure class="atp-shot">
  <img src="../assets/images/ab-report-top.png" alt="A/B report top showing verdict banner, creatives compared, KPIs, and diverging paired-delta chart">
  <figcaption>A/B report top — verdict banner, headline stats, win-share split, and diverging paired-delta chart (green bars + <code>*</code> = Holm-significant).</figcaption>
</figure>

### Exact stats table, segment splits, synthesis & persona table
Below the chart you get:

- **Per-dimension statistical table**: `Paired n`, `Mean A`, `Mean B`, `Δ (B − A)`, `95% CI`, `Effect r`, `Wilcoxon p`, `Holm p`, and signal badge.
- **Segment split breakdown**: breaks wins and `Δ (B − A)` down by **Stance**, **Price sensitivity**, **Pain point**, **Interest**, and **Category familiarity** — automatically surfacing a warning banner when different buyer slices favor different creatives.
- **Creative diagnosis & next iteration**: *Why the winner led*, *What the other creative did better (steal for Variant C)*, *Segment & minority views*, and *Recommended next tests*.
- **Per-persona paired choices**: side-by-side scores, resolved pick (`Variant A`, `Variant B`, `Tie`, or `Flipped → Tie`), rationale with verified `A:`/`B:` refs, and a **Probe** button.

<figure class="atp-shot">
  <img src="../assets/images/ab-report-stats.png" alt="A/B report statistical table, 2x2 segment split breakdown, comparative synthesis, and per-persona paired table">
  <figcaption>A/B report details — exact stats table, 2×2 segment split breakdown, Variant C synthesis, and per-persona Probe triggers.</figcaption>
</figure>

!!! tip "Deep mathematical reference"
    For exact formulas, DP complexity, worked numeric examples, and verdict thresholds, see the **[Statistical Engine](../reference/statistics.md)** reference. For plain-English definitions of every tooltip, see the **[Tooltips & Rubric Glossary](../reference/tooltips-glossary.md#ab-test-statistical-tooltips)**.
