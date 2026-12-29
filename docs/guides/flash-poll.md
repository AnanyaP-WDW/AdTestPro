# Flash Poll Guide

**Flash Poll** evaluates a single ad creative against a structured coverage panel of 1–25 synthetic buyer personas in ~1–3 minutes. Use it to spot unclear messaging, missing proof cues, skeptical objections, and buyer-slice friction *before* launching spend or running human studies.

## Three-step workflow

### Step 1 — Creative & objective
Choose your **creative type**, upload a PNG or JPEG (up to **15 MB** / **40 MP**), and state your campaign objective. Click **Load sample brief** to populate a complete example brief with the bundled `sample-ad.jpg` creative.

| Creative type | Viewing context given to personas | Extra notes |
|---|---|---|
| **Image ad** | Standard social/feed ad creative | Default (`extract_ad-v2`) |
| **Banner** | Small display slot while scanning a page; text/logo may be tiny and surroundings compete for attention | Checks against 9 standard IAB sizes (warns, never blocks, on non-standard sizes: `300×250`, `336×280`, `728×90`, `300×600`, `320×50`, `970×250`, `160×600`, `300×50`, `468×60`) |
| **Design comp** | Desktop considered review; interaction states and responsiveness are not shown | Uncertainty block explicitly notes static-comp limitation |

<figure class="atp-shot">
  <img src="../assets/images/flash-poll-brief.png" alt="Flash Poll Step 1 creative upload and Step 2 audience brief">
  <figcaption>Step 1 &amp; 2 — Creative upload, objective, and brief-grounded audience inputs.</figcaption>
</figure>

### Step 2 — Audience brief
Personas are constructed **only** from supplied brief facts (mandatory: product description, objective, age range 13–100, location, interests, pain points, category familiarity; optional: gender constraint, price sensitivity, brand familiarity). Missing optional fields stay `None` — they are never fabricated.

### Step 3 — Research setup
Pick **1 to 5 rubrics** from the 10-dimension bank (see [complete rubric anchors](../reference/tooltips-glossary.md#rubric-dimensions-15-behavioral-anchors)) and choose a **panel size** of **1–25 personas** (`12` is the balanced default).

<figure class="atp-shot">
  <img src="../assets/images/research-setup.png" alt="Ten-rubric research setup selector and panel size input">
  <figcaption>Step 3 — Choose up to 5 anchored 1–5 rubrics and a panel size between 1 and 25.</figcaption>
</figure>

## Live progress (close-tab safe)

Evaluations execute server-side in a shielded background task. Closing or refreshing the tab never loses a run — reopening `/` or `/runs/{id}/live` returns you to live progress.

<figure class="atp-shot">
  <img src="../assets/images/flash-poll-live.png" alt="Flash Poll live progress view showing answered personas and progress bar">
  <figcaption>Live progress view while personas answer independently in parallel.</figcaption>
</figure>

## How the Flash Poll pipeline works

```mermaid
flowchart TD
    A["Brief + Creative<br/>(/evaluate or POST /api/evaluations)"] --> B{"P1 · Validate<br/>(pure Python)"}
    B --> C["P3 · build_coverage_matrix<br/>(coprime stride, pure Python)"]
    C --> D["P3 · generate_personas<br/>(LLM + 1 repair max)"]
    D --> E{"P4 · Deterministic validator<br/>(age, location, gender, sensitive patterns)"}
    E -->|"fail (1 repair)"| D
    E -->|"pass"| F["Consistency audit<br/>(LLM advisory)"]
    F --> G["E3 · extract_ad<br/>(vision model: obs vs. interp)"]
    G --> H["S2 · collect_responses<br/>(parallel × N, pool[i % len])"]
    H --> I{"S3 · aggregate<br/>(pure Python — FROZEN)"}
    I --> J["S4 · synthesize + minority rule<br/>(LLM text only)"]
    J --> K["S5 · critic audit<br/>(cannot modify scores)"]
    K --> L["SQLite + Web Report + PDF + Probe"]

    classDef llm fill:#e8edfb,stroke:#1e4bc8,color:#16181d;
    classDef py fill:#e4f2e9,stroke:#14663c,color:#16181d;
    classDef out fill:#f3ecfb,stroke:#6b3fa0,color:#16181d;
    class D,F,G,H,J,K llm;
    class B,C,E,I py;
    class A,L out;
```

### Key rigor guarantees
- **Coprime coverage matrix (`build_coverage_matrix`)**: Guarantees unique combinations across `(pain_point × interest × familiarity × price_sensitivity × stance)` without repeating at 12 for larger panels. Every slot also receives decision-relevant modifiers (`decision_driver`, `top_objection`, `proof_need`).
- **Observation vs. interpretation split**: Visible text, brand, price, and CTA require `evidence_quote`; missing elements stay `unknown`. Interpretations reference verified observation IDs only.
- **Explicit `not_enough_information` (NEI)**: When a creative omits key evidence (e.g., teaser ad with no brand or price), personas output NEI instead of guessing a low rating.
- **Frozen arithmetic**: `aggregate()` runs in pure Python and snapshots JSON before synthesis and critic run — `assert scores.model_dump_json() == frozen` enforces that no LLM call can ever shift a number.
- **Disagreement & minority preservation**: Dimensions with `stdev > 1.0` or `range >= 3` trigger disagreement flags and force synthesis to surface minority objections explicitly (`sentiment: "minority"`).

## Reading the generated report

<figure class="atp-shot">
  <img src="../assets/images/flash-poll-report.png" alt="Flash Poll report showing KPI cards, buyer-fit readout, and dimension scores">
  <figcaption>Top of a completed Flash Poll report — status strip, At a glance diagnostic brief, Audience fit &amp; friction leaks, and Recommended next actions.</figcaption>
</figure>

### Distribution curves & collapsible warnings
Visual summary → **Distribution** renders smooth monotone-cubic SVG frequency curves (`1 → 5`) with shaded area, exact integer counts, dashed mean marker, and amber polarization highlight whenever a dimension shows high disagreement. Run warnings are collapsed inside a `<details>` banner on Web (and automatically expanded in PDF exports).

<figure class="atp-shot">
  <img src="../assets/images/distribution-curves.png" alt="Monotone-cubic SVG rating distribution curves with mean marker and polarization highlight">
  <figcaption>Distribution curves — spot skewed consensus vs. polarized splits at a glance (amber = disagreement).</figcaption>
</figure>

<figure class="atp-shot">
  <img src="../assets/images/warnings-tooltips.png" alt="Collapsible run warnings banner and plain-English hover tooltip">
  <figcaption>Collapsible warnings banner and hover/focus plain-English tooltips on every report heading and metric.</figcaption>
</figure>

### Methodology & run receipt
Every Flash Poll report ends with a visible **Methodology & run receipt** card matching A/B reports — citing the experimental protocol, model debiasing mix, scoring model bar chart, uncertainty caveats, pipeline/schema versions, token spend, estimated cost, and cumulative model time.

<figure class="atp-shot">
  <img src="../assets/images/flash-poll-receipt.png" alt="Flash Poll Methodology and run receipt card showing model mix and token receipt">
  <figcaption>Flash Poll Methodology &amp; run receipt — full audit trail on both Web and PDF.</figcaption>
</figure>
