# Reading Reports Playbook

Shift your mental model from *"what score did my ad get?"* to **"where does this ad lose my buyer, who does it fail for, and what should I test next?"**

## Signal strength hierarchy (highest → lowest)

| Rank | What to look at | Signal strength | How to use it |
|---|---|---|---|
| **1** | **Friction & message-leak diagnostics** | **Strongest** | Compare dimensions *within* a run (e.g., Clarity `4.4` vs. Credibility `2.6`). Inspect missing `unknown` elements and NEI counts to catch buried CTAs, vague offers, or unsupported claims. |
| **2** | **Audience-angle fit & objection discovery** | **Very strong** | Read buyer-slice bars (`stance`, `price_sensitivity`, `pain_emphasis`) and minority themes. Disagreement often reveals which buyer slice bounces. |
| **3** | **Killing weak drafts before spend** | **Strong (especially A/B)** | Cut confusing or generic variants in 2 minutes before paying for live impressions or human panels. |
| **4** | **Exact absolute score numbers** | **Low signal** | `3.82` vs. `3.95` is noise. Treat absolute numbers as a visual compass to spot weak dimensions — never as a pass/fail grade. |
| **5** | **Action intent / conversion claims** | **Weakest** | Even humans over-report purchase intent in surveys; LLMs amplify that bias. Read *Action intent* as *"is the next step clear and compelling?"*, never *"will they buy?"*. |

## Building Variant C from an A/B test

1. **Check the verdict tier first**:
   - <span class="atp-badge atp-badge--ok">clear_leader</span> — strong directional winner within synthetic screening; validate live with real media spend.
   - <span class="atp-badge atp-badge--warn">directional_lean</span> — promising lead, but didn't pass every gate (sample size, `p < 0.05`, `≥ 70%` consistency). Look at which dimensions moved.
   - <span class="atp-badge atp-badge--neutral">inconclusive</span> — variants are too close, or the judge flipped order frequently. Inspect segment splits.
2. **Check Segment Split Breakdown**: if Variant A wins *price-sensitive* buyers while Variant B wins *skeptical* buyers, don't force one universal ad — run audience-matched ad sets.
3. **Read "What the other creative did better"**: combine the winner's strongest proof cue with the runner-up's clearest hook into **Variant C**, then re-test!
4. **Probe 2–3 skeptical personas** before designing Variant C to catch unaddressed objections.

## Web vs. PDF export parity

Both the interactive web report and WeasyPrint PDF (`GET /runs/{id}/report.pdf`) include the **exact same partial template** (`_report_sections.html` or `_ab_report_sections.html`) fed by the same pure-Python view dict — so numbers, charts, and tables cannot disagree. Both surfaces follow the same **diagnostic-first memo order**:

- **Flash Poll**: `At a glance` (with compact creative anchor) → `Audience fit & friction` (directional readout → message leaks & buyer objections → buyer-slice bars) → `Recommended next actions` → `Audience themes` → `Visual summary` → `Dimension scores` → `Coverage panel` → `Structured extraction` → `Run context` → `Methodology & run receipt`.
- **A/B Test**: `Verdict` → `Creatives compared` (with decisive split bar) → `Creative diagnosis & next iteration` → `Segment split breakdown` → `Dimension-by-dimension paired lift` → `Statistical validation summary` → `Per-persona paired choices` → `Methodology & run receipt`.

| Surface element | Web report | PDF export |
|---|---|---|
| All scores, p-values, CIs, verdicts, tables | Yes | Yes (identical) |
| SVG charts (`radar_svg`, `distribution_svg`, `ab_delta_svg`) | Yes | Yes (inlined SVG data URIs) |
| Methodology & run receipt card | Yes | Yes |
| Run warnings `<details>` | Collapsed by default | Expanded automatically |
| Hover/focus tooltips (`ⓘ`) | Yes | Omitted (`for_pdf=True`) |
| **Probe** buttons & slide-over drawer | Yes | Omitted (`for_pdf=True`) |
