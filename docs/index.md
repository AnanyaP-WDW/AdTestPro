<img src="assets/banner-light.svg" alt="AdTestPro — synthetic testing for ad creatives" class="atp-banner atp-banner--light">
<img src="assets/banner-dark.svg" alt="AdTestPro — synthetic testing for ad creatives" class="atp-banner atp-banner--dark">

# Test ad creatives before you spend a dollar

**Catch confusing hooks, missing proof cues, and audience–angle mismatches in two minutes — before live media spend or human focus groups.**

AdTestPro is an open-core, self-hosted creative-screening platform built on FastAPI, pure-Python statistical validation, and your own LLM provider keys. Run **Flash Polls** on a single creative or **Synthetic A/B Tests** comparing two variants on the exact same buyer panel, probe skeptical personas with follow-up questions, and export client-ready PDF memos.

<div class="atp-hero-actions">
  <a href="getting-started/quickstart/" class="atp-btn atp-btn--primary">Get started in 2 minutes →</a>
  <a href="https://adtest.pro/" class="atp-btn">Visit adtest.pro ↗</a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro" class="atp-btn">Source on GitHub ↗</a>
</div>

!!! warning "Honest label"
    AdTestPro produces **schema-valid, evidence-linked ad evaluations**. It is an experimental pre-spend screening filter — **not** a replacement for human research — and it makes **no CTR, sales, or causal-lift claims**.

## Start here

| Guide | What you will learn |
|---|---|
| **[Quickstart](getting-started/quickstart.md)** | Run AdTestPro with the one-line installer, Docker Compose, plain Docker, or local Python in under 2 minutes. |
| **[Flash Poll](guides/flash-poll.md)** | Screen one image ad, display banner, or design comp against 1–25 structured personas. |
| **[Synthetic A/B Testing](guides/ab-testing.md)** | Compare Variant A vs. Variant B with position-swap debiasing and exact non-parametric stats. |
| **[Bounded Persona Probe](guides/persona-probe.md)** | Ask any persona directed follow-up questions with frozen scores and anti-sycophancy grounding. |
| **[Tooltips & Rubric Glossary](reference/tooltips-glossary.md)** | Every tooltip verbatim, all 10 rubric dimensions (1–5 anchors), leak reads, and plain-English stats meanings. |
| **[Statistical Engine](reference/statistics.md)** | Exact Sign test, Wilson CI, exact Wilcoxon DP, Holm-Bonferroni, and seeded bootstrap CIs. |
| **[REST API & Routes](reference/api.md)** | Multipart API endpoints, idempotency, health probes, and error codes. |
| **[Changelog & Releases](project/changelog.md)** | Release history, statistical upgrades, and recent installer & UI improvements. |
| **[Scientific References](research/references.md)** | Peer-reviewed papers grounding persona specificity, A/B testing, judge debiasing, and statistics. |

## Built for three creative workflows

=== "Performance marketers & media buyers"
    Cut weak drafts before spending media budget. Use **Flash Poll** to catch missing proof cues and unclear CTAs, then run **Synthetic A/B Tests** with segment splits to see whether skeptical vs. receptive buyers prefer different angles.

=== "Founders & solo growth builders"
    Test positioning in minutes for cents per run instead of waiting weeks for panels. Click **Load sample brief** or **Load sample A/B test** to see a complete evidence-linked report immediately, then swap in your own creatives.

=== "Creative strategists & designers"
    Separate *what is literally visible* from *what the AI interprets* using structured extraction. Use **What the other creative did better** on A/B reports to assemble a stronger hybrid **Variant C**, and probe hesitant personas before the next design pass.

## Open-core & deployment paths

Run the full platform free on your own machine or server under GNU GPLv3 — zero feature-gating on statistics, persona probing, or PDF export.

<div class="atp-paths-grid">
  <article class="atp-path-card">
    <span class="atp-path-card__pill atp-path-card__pill--ok">Open Source · GPLv3</span>
    <h3>Self-Hosted</h3>
    <div class="atp-path-card__price">$0 forever · BYOK</div>
    <p class="atp-path-card__desc">For marketers, founders, researchers, and internal teams running AdTestPro locally or on a private server.</p>
    <ul>
      <li>Full Flash Poll, Synthetic A/B, Persona Probe, and PDF export</li>
      <li>One-line Docker installer or local Python</li>
      <li>OpenRouter, OpenAI, Anthropic, DeepSeek, or local Ollama</li>
    </ul>
    <div class="atp-path-card__footer"><a href="getting-started/quickstart/">Self-host in 2 minutes →</a></div>
  </article>

  <article class="atp-path-card atp-path-card--featured">
    <span class="atp-path-card__pill atp-path-card__pill--accent">Dual-Licensed</span>
    <h3>Commercial</h3>
    <div class="atp-path-card__price">Custom · per-dev, team, or org</div>
    <p class="atp-path-card__desc">For agencies, ad-tech platforms, and teams embedding AdTestPro into closed-source or white-labeled products.</p>
    <ul>
      <li>No GPLv3 source-disclosure obligations</li>
      <li>White-label client reporting &amp; proprietary integration rights</li>
      <li>Priority support and commercial invoicing</li>
    </ul>
    <div class="atp-path-card__footer"><a href="https://adtest.pro/license">Explore Commercial License ↗</a></div>
  </article>

  <article class="atp-path-card">
    <span class="atp-path-card__pill atp-path-card__pill--warn">Coming later</span>
    <h3>AdTestPro Cloud</h3>
    <div class="atp-path-card__price">Waitlist · early access</div>
    <p class="atp-path-card__desc">Managed hosting for marketers and agencies who want zero Docker setup and shareable team reports.</p>
    <ul>
      <li>No server setup or API key plumbing</li>
      <li>Team workspaces &amp; shared run history</li>
      <li>Shareable diagnostic memo links for stakeholders</li>
    </ul>
    <div class="atp-path-card__footer"><a href="https://adtest.pro/#pricing">Join the Cloud waitlist ↗</a></div>
  </article>
</div>

## Product tour

<figure class="atp-shot">
  <img src="assets/images/flash-poll-report.png" alt="Flash Poll evaluation report with KPIs, buyer-fit diagnostics, and dimension scores">
  <figcaption>Flash Poll report — ranked dimension means, buyer-slice diagnostics, friction leaks, and evidence-linked recommendations.</figcaption>
</figure>

<figure class="atp-shot">
  <img src="assets/images/ab-report-top.png" alt="Synthetic A/B test report showing verdict banner, side-by-side creatives, KPI cards, and diverging paired-delta chart">
  <figcaption>Synthetic A/B test report — deterministic verdict tier, blinded head-to-head split, exact p-values, and diverging paired-delta chart with 95% bootstrap CIs.</figcaption>
</figure>

<figure class="atp-shot">
  <img src="assets/images/runs.png" alt="Local SQLite run history table showing A/B test and Flash poll badges">
  <figcaption>Local SQLite history (<code>adtestpro.db</code>) storing both Flash Poll and A/B test runs with one-click Web and PDF reports.</figcaption>
</figure>

## Sample unedited PDF reports

Want to inspect real outputs before installing anything?

- [Instantly — automated outreach (PDF, 25-persona panel)](https://github.com/AnanyaP-WDW/AdTestPro/blob/main/examples/instantly-automated-outreach.pdf)
- [AI remodelling estimates (PDF, 25-persona panel)](https://github.com/AnanyaP-WDW/AdTestPro/blob/main/examples/ai-remodelling-estimates.pdf)
- [Northbrew cold brew (PDF, 12-persona panel)](https://github.com/AnanyaP-WDW/AdTestPro/blob/main/examples/adtestpro-eval-a670a082edff.pdf)
