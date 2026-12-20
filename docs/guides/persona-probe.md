# Bounded Persona Probe

Clicking **Probe** on any persona inside a **Flash Poll** or **Synthetic A/B Test** report opens a slide-over diagnostic drawer where you can interrogate *why* that buyer reacted the way they did — or test a quick headline/offer hypothesis.

<figure class="atp-shot">
  <img src="../assets/images/probe-drawer.png" alt="Bounded Diagnostic Persona Probe slide-over drawer showing frozen scores, starter prompts, and grounded reply">
  <figcaption>Bounded diagnostic probe — original scores stay frozen while replies cite verified creative observations.</figcaption>
</figure>

## Why it is bounded (and not a freeform chatbot)

In open-ended chat, LLMs quickly turn sycophantic: if a marketer asks *"Would a 30-day guarantee fix that?"*, a naive chatbot agrees immediately, destroying diagnostic honesty. AdTestPro prevents this with four structural guardrails:

1. **Pinned context**: injects the persona's full JSON (`situation`, `job_to_be_done`, `objections`, `proof_needs`, `switching_cost`, `stance`), the creative extraction(s), and the persona's **frozen** ratings/explanations (plus head-to-head choice on A/B runs).
2. **Anti-sycophancy instructions**: explicitly tells the persona **not** to revise scores, apologize away low ratings, or flatter the user — and to name remaining skepticism even when a proposed change helps.
3. **Server-verified evidence IDs**: cited observation IDs are filtered against the run's actual extraction (`o1` for Flash Poll; `A:o1` / `B:o2` for A/B). Hallucinated IDs are stripped before returning to the UI.
4. **Hard turn cap (`MAX_PROBE_TURNS = 5`)**: keeps exploration sharp, focused, and inexpensive per session. Stored evaluation JSON and statistics are **never mutated** (verified bit-for-bit in tests).

## One-click starter prompts

=== "Flash Poll probes"
    | Button | Prompt sent | Best for |
    |---|---|---|
    | **Biggest blocker?** | *What's the #1 reason you wouldn't click this ad?* | Pinpointing primary friction |
    | **Least believable claim?** | *Which claim in this ad felt least believable, and why?* | Spotting trust leaks |
    | **Missing proof?** | *What single piece of proof is missing for you to trust this?* | Finding high-leverage proof additions |
    | **Test a headline rewrite…** | Pre-fills: *If the headline instead said: "" — would that address your concern?* | Quick copy direction test |

=== "A/B Test probes"
    | Button | Prompt sent | Best for |
    |---|---|---|
    | **Decisive difference?** | *What was the single decisive difference that made you pick one creative over the other?* | Isolating the real winning lever |
    | **What did the other do better?** | *What did the creative you DIDN'T pick actually do better?* | Stealing strong ideas from the runner-up |
    | **Test hybrid Variant C** | *If we built a hybrid Variant C combining the best hook from A with the strongest proof from B, what objection would still hold you back?* | Stress-testing a combined draft |
    | **Test custom Variant C…** | Pre-fills: *If Variant C instead led with: "" — would that beat both A and B for you?* | Testing a new hook or offer |

## Response metadata

Every reply includes three structured diagnostic signals:

- **`persona_driver`** — the specific objection, proof need, or stance driving the answer.
- **`stance_shift`** — directional read (`unchanged`, `slightly_more_open`, or `more_skeptical`). Saved report scores stay frozen regardless.
- **`cited_evidence_ids`** — clickable links straight back to the creative's structured extraction rows.

## API usage

The drawer calls `POST /api/runs/{evaluation_id}/probe`, which automatically detects whether the stored run is a Flash Poll or an A/B test. See [REST API & Routes](../reference/api.md#post-apirunsevaluation_idprobe).
