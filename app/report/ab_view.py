"""A/B test report view model. One pure builder feeds both web (ab_results.html) and PDF."""

from __future__ import annotations

import os
from collections import Counter
from typing import Any, Optional

from app.core.media import KIND_LABELS
from app.core.models import ABTestResult
from app.report.charts import ab_delta_svg
from app.report.view import (
    FAMILIARITY_ORDER,
    QUESTION_LABELS,
    QUESTION_TOOLTIPS,
    STANCE_ORDER,
    STATUS_LABELS,
    _humanize,
    _trace_stats,
    _valid_rating,
)

AB_STAT_TOOLTIPS = {
    "verdict": (
        "Deterministic screening verdict combining head-to-head preference, exact sign-test p-value, "
        "position-swap consistency, and paired pointwise rubric lift. Never predicts live ROAS."
    ),
    "head_to_head": (
        "Within-subject blinded preference across the shared panel. Position-flipped pairs are forced "
        "to ties rather than counted as wins."
    ),
    "sign_test": (
        "Exact two-sided Binomial test on decisive head-to-head wins (H0: 50/50 split). "
        "p < 0.05 means the win split is unlikely by chance within this panel."
    ),
    "wilson_ci": (
        "Wilson 95% confidence interval for Creative B's decisive preference share — more accurate "
        "than normal approximations on small panels (n = 8–25)."
    ),
    "position_consistency": (
        "Share of personas that made the same choice when presentation order flipped from (A,B) to (B,A). "
        "Below 70% signals judge order-instability (Zheng et al., NeurIPS 2023)."
    ),
    "composite_delta": (
        "Average within-subject score lift (Creative B minus Creative A) across all rated rubrics, "
        "with a deterministic 95% paired bootstrap confidence interval."
    ),
    "paired_delta": (
        "Mean paired difference (B − A) computed within the same personas. Positive favors Creative B; "
        "negative favors Creative A."
    ),
    "bootstrap_ci": (
        "Deterministic 95% paired bootstrap confidence interval (2,000 resamples). Intervals crossing 0.0 "
        "indicate directional noise on that dimension."
    ),
    "wilcoxon_p": (
        "Exact small-sample two-sided Wilcoxon signed-rank p-value (computed via exact subset-sum DP). "
        "Non-parametric: requires no normality assumption on 1–5 Likert ratings."
    ),
    "holm_p": (
        "Holm-Bonferroni step-down adjusted p-value across all tested rubrics. Controls false positives "
        "(Family-Wise Error Rate ≤ 0.05) when testing up to 5 dimensions simultaneously."
    ),
    "effect_r": (
        "Rank-biserial correlation r ∈ [−1, +1]: magnitude and direction of paired dominance "
        "(|r| ≥ 0.50 = large effect; positive favors B, negative favors A)."
    ),
    "segment_split": (
        "Head-to-head preference and paired score delta grouped by buyer slice. Reveals whether "
        "different segments (e.g. skeptical vs. receptive buyers) prefer different creatives."
    ),
    "probe_ab": (
        "Ask any panel participant directed follow-up questions about why they preferred one variant "
        "or how a hybrid Variant C would land. Original A/B scores and choices stay frozen."
    ),
}


def _fmt_p(p: Optional[float]) -> str:
    if p is None:
        return "—"
    if p < 0.001:
        return "<0.001"
    return f"{p:.3f}"


def _fmt_p_clause(p: Optional[float]) -> str:
    if p is None:
        return "p = —"
    if p < 0.001:
        return "p < 0.001"
    return f"p = {p:.3f}"


def _fmt_delta(d: Optional[float]) -> str:
    if d is None:
        return "—"
    return f"{d:+.2f}"


def _answer_map(responses) -> dict[tuple[str, str], Any]:
    out: dict[tuple[str, str], Any] = {}
    for r in responses:
        for a in r.answers:
            out[(r.persona_id, a.question_id)] = a
    return out


def _persona_mean(pid: str, answers: dict[tuple[str, str], Any], qids: list[str]) -> Optional[float]:
    vals = [r for q in qids if (r := _valid_rating(answers.get((pid, q)))) is not None]
    return round(sum(vals) / len(vals), 2) if vals else None


def _segment_splits(
    personas,
    pw_map: dict[str, Any],
    means_a: dict[str, Optional[float]],
    means_b: dict[str, Optional[float]],
) -> tuple[list[dict], bool]:
    """Head-to-head wins and paired score delta sliced by buyer attributes."""
    axes = (
        ("Stance", "stance", STANCE_ORDER),
        ("Price sensitivity", "price_sensitivity", ["low", "medium", "high"]),
        ("Pain point", "pain_emphasis", None),
        ("Interest", "interest_emphasis", None),
        ("Category familiarity", "category_familiarity", FAMILIARITY_ORDER),
    )
    splits: list[dict] = []
    divergent = False
    for title, key, order in axes:
        groups: dict[str, list[str]] = {}
        for p in personas:
            val = getattr(p, key, None)
            if val in (None, ""):
                continue
            groups.setdefault(str(val), []).append(p.id)
        if len(groups) < 2:
            continue
        keys = [k for k in (order or []) if k in groups] + sorted(
            k for k in groups if k not in (order or [])
        )
        rows = []
        leaders: set[str] = set()
        for k in keys:
            ids = groups[k]
            wa = sum(1 for pid in ids if pw_map.get(pid) and pw_map[pid].resolved_choice == "A")
            wb = sum(1 for pid in ids if pw_map.get(pid) and pw_map[pid].resolved_choice == "B")
            ties = len(ids) - wa - wb
            diffs = [
                means_b[pid] - means_a[pid]
                for pid in ids
                if means_a.get(pid) is not None and means_b.get(pid) is not None
            ]
            avg_delta = round(sum(diffs) / len(diffs), 2) if diffs else None
            if wb > wa:
                leader = "B"
            elif wa > wb:
                leader = "A"
            else:
                leader = "tie"
            if leader in ("A", "B") and len(ids) >= 2:
                leaders.add(leader)
            rows.append({
                "label": k,
                "count": len(ids),
                "wins_a": wa,
                "wins_b": wb,
                "ties": ties,
                "mean_delta": avg_delta,
                "delta_fmt": _fmt_delta(avg_delta),
                "leader": leader,
                "persona_ids": ids,
            })
        if len(leaders) == 2:
            divergent = True
        splits.append({"title": title, "key": key, "rows": rows})
    return splits, divergent


def build_ab_report_view(result: ABTestResult, question_ids: Optional[list[str]] = None) -> dict:
    """Derive every datum rendered by ab_results.html and ab_report_pdf.html."""
    st = result.stats
    qids = list(
        question_ids
        or [d.question_id for d in st.per_dimension]
        or [q.question_id for q in result.scores_a.per_question]
    )
    personas = list(result.personas.personas) if result.personas else []
    ans_a = _answer_map(result.responses_a)
    ans_b = _answer_map(result.responses_b)
    pw_map = {o.persona_id: o for o in result.pairwise}

    label_a = result.label_a or "Creative A"
    label_b = result.label_b or "Creative B"

    # -- Verdict banner copy (honest-label framing) --
    winner_name = label_b if st.winner == "B" else (label_a if st.winner == "A" else "No clear winner")
    if st.verdict == "clear_leader":
        verdict_title = f"{winner_name} leads in synthetic screening"
        verdict_tone = "ok"
        verdict_subtitle = (
            f"Statistically significant within-subject preference (exact sign test {_fmt_p_clause(st.sign_test_p)}) "
            f"with {round(st.position_consistency_rate * 100)}% order consistency. "
            "Validate top direction with live media spend or human research."
        )
    elif st.verdict == "directional_lean":
        verdict_title = f"Directional lean toward {winner_name}"
        verdict_tone = "warn"
        verdict_subtitle = (
            "Directional advantage detected, but did not meet all high-confidence statistical gates "
            "(sample size, sign test p < 0.05, and ≥70% swap consistency). Consider iterating or expanding the panel."
        )
    else:
        verdict_title = "Inconclusive — no reliable winner"
        verdict_tone = "neutral"
        verdict_subtitle = (
            "The panel did not reliably separate Creative A and Creative B after position-swap debiasing "
            "and multiple-testing correction. Inspect segment splits to see if buyer slices diverge."
        )

    confidence_label = {"high": "High confidence", "moderate": "Moderate confidence", "low": "Low confidence"}.get(
        st.confidence_tier, st.confidence_tier
    )

    # -- Dimension comparison rows --
    dim_rows = []
    for d in st.per_dimension:
        lbl = QUESTION_LABELS.get(d.question_id, d.question_id)
        dim_rows.append({
            "id": d.question_id,
            "label": lbl,
            "tooltip": QUESTION_TOOLTIPS.get(d.question_id, ""),
            "n_paired": d.n_paired,
            "mean_a": d.mean_a,
            "mean_b": d.mean_b,
            "mean_a_fmt": f"{d.mean_a:.2f}" if d.mean_a is not None else "—",
            "mean_b_fmt": f"{d.mean_b:.2f}" if d.mean_b is not None else "—",
            "mean_delta": d.mean_delta,
            "delta_fmt": _fmt_delta(d.mean_delta),
            "ci_low": d.ci_low,
            "ci_high": d.ci_high,
            "ci_fmt": f"[{d.ci_low:+.2f}, {d.ci_high:+.2f}]" if d.ci_low is not None and d.ci_high is not None else "—",
            "wilcoxon_p": d.wilcoxon_p,
            "wilcoxon_p_fmt": _fmt_p(d.wilcoxon_p),
            "holm_p": d.holm_p,
            "holm_p_fmt": _fmt_p(d.holm_p),
            "effect_size_r": d.effect_size_r,
            "effect_r_fmt": f"{d.effect_size_r:+.2f}" if d.effect_size_r is not None else "—",
            "significant": d.significant,
            "winner": d.winner,
            "winner_label": label_b if d.winner == "B" else (label_a if d.winner == "A" else "Tie"),
        })

    delta_svg_uri = ab_delta_svg(dim_rows, label_a, label_b)

    # -- Per-persona paired rows & Probe Drawer snapshot --
    means_a = {p.id: _persona_mean(p.id, ans_a, qids) for p in personas}
    means_b = {p.id: _persona_mean(p.id, ans_b, qids) for p in personas}
    resp_model_map = {r.persona_id: r.model for r in result.responses_a}
    persona_rows = []
    persona_cards = []
    for p in personas:
        ma = means_a.get(p.id)
        mb = means_b.get(p.id)
        delta = round(mb - ma, 2) if (ma is not None and mb is not None) else None
        pw = pw_map.get(p.id)
        choice = pw.resolved_choice if pw else "tie"
        consistent = pw.position_consistent if pw else True
        model = (pw.model if pw and pw.model else resp_model_map.get(p.id)) or result.trace.model
        choice_label = label_b if choice == "B" else (label_a if choice == "A" else "Tie")

        ans_list_a = []
        ans_list_b = []
        for q in qids:
            aa = ans_a.get((p.id, q))
            if aa is not None:
                ans_list_a.append({
                    "question_id": q, "label": QUESTION_LABELS.get(q, q),
                    "rating": _valid_rating(aa), "explanation": aa.explanation,
                })
            ab = ans_b.get((p.id, q))
            if ab is not None:
                ans_list_b.append({
                    "question_id": q, "label": QUESTION_LABELS.get(q, q),
                    "rating": _valid_rating(ab), "explanation": ab.explanation,
                })

        persona_rows.append({
            "id": p.id,
            "segment": p.segment,
            "stance": p.stance,
            "price_sensitivity": p.price_sensitivity,
            "pain_emphasis": p.pain_emphasis,
            "mean_a": ma,
            "mean_b": mb,
            "mean_a_fmt": f"{ma:.2f}" if ma is not None else "—",
            "mean_b_fmt": f"{mb:.2f}" if mb is not None else "—",
            "delta": delta,
            "delta_fmt": _fmt_delta(delta),
            "choice": choice,
            "choice_label": choice_label,
            "position_consistent": consistent,
            "pass_ab_choice": pw.pass_ab_choice if pw else None,
            "pass_ba_choice": pw.pass_ba_choice if pw else None,
            "rationale": pw.rationale if pw else "",
            "winning_evidence_ids": list(pw.winning_evidence_ids) if pw else [],
            "model": model,
        })
        persona_cards.append({
            "id": p.id,
            "segment": p.segment,
            "stance": p.stance,
            "price_sensitivity": p.price_sensitivity,
            "category_familiarity": p.category_familiarity,
            "situation": p.situation,
            "job_to_be_done": p.job_to_be_done,
            "current_solution": p.current_solution,
            "objections": list(p.objections),
            "proof_needs": list(p.proof_needs),
            "switching_cost": p.switching_cost,
            "mean": mb,
            "mean_a": ma,
            "mean_b": mb,
            "delta": delta,
            "choice": choice,
            "choice_label": choice_label,
            "position_consistent": consistent,
            "rationale": pw.rationale if pw else "",
            "answers": ans_list_b,
            "answers_a": ans_list_a,
            "answers_b": ans_list_b,
        })

    # -- Segment splits --
    segment_splits, has_divergent_segments = _segment_splits(personas, pw_map, means_a, means_b)

    # -- Debiasing receipt --
    from app.core.settings import VENDOR_NAMES, pool_vendors
    scoring_models: list[str] = []
    for c in result.trace.calls:
        if c.stage in ("respond", "pairwise_ab", "pairwise_ba") and c.model not in scoring_models:
            scoring_models.append(c.model)
    vendors = pool_vendors(scoring_models)
    vendor_txt = ", ".join(VENDOR_NAMES.get(v, v) for v in vendors) if vendors else "—"
    mix_note = None
    if scoring_models:
        mix_note = (
            f"Paired-model debiasing: {len(scoring_models)} model(s) across {len(vendors)} "
            f"vendor(s) [{vendor_txt}] — each persona used the exact same model on A, B, and pairwise passes"
        )
        if len(vendors) == 1:
            mix_note += " (single-family pool)"

    total_ties = st.true_ties + st.position_flipped_ties
    decisive = st.decisive_n
    win_share_b_pct = round(st.win_rate_b * 100, 1) if st.win_rate_b is not None else 50.0
    win_share_a_pct = round(100.0 - win_share_b_pct, 1) if decisive else 50.0
    win_ci_pct = (
        f"{round(st.win_rate_b_ci_low * 100)}–{round(st.win_rate_b_ci_high * 100)}%"
        if st.win_rate_b_ci_low is not None and st.win_rate_b_ci_high is not None
        else "—"
    )

    media_a = result.media_a
    media_b = result.media_b
    media_kind = media_a.kind if media_a else "image"

    strat_a = [_humanize(s) for s in (result.extraction_a.persuasion_strategies if result.extraction_a else [])]
    strat_b = [_humanize(s) for s in (result.extraction_b.persuasion_strategies if result.extraction_b else [])]
    model_counts = Counter(r["model"] for r in persona_rows if r.get("model"))
    configured_pool = [m.strip() for m in os.getenv("ADTESTPRO_MODELS", "").split(",") if m.strip()]

    return {
        "result": result,
        "experiment_type": "ab_test",
        "label_a": label_a,
        "label_b": label_b,
        "media_kind": media_kind,
        "media_label": KIND_LABELS.get(media_kind, "Image ad"),
        "media_a_dims": f"{media_a.width}×{media_a.height} px" if media_a and media_a.width else None,
        "media_b_dims": f"{media_b.width}×{media_b.height} px" if media_b and media_b.width else None,
        "strategies_a": strat_a,
        "strategies_b": strat_b,
        "status_label": STATUS_LABELS.get(result.status, (result.status, "warn"))[0],
        "status_kind": STATUS_LABELS.get(result.status, (result.status, "warn"))[1],
        "q_labels": QUESTION_LABELS,
        "q_tooltips": QUESTION_TOOLTIPS,
        "stat_tooltips": AB_STAT_TOOLTIPS,
        "question_ids": qids,
        "selected_labels": [QUESTION_LABELS.get(q, q) for q in qids],
        "panel_size": len(personas),
        # -- Verdict & headline stats --
        "stats": st,
        "winner_name": winner_name,
        "verdict_title": verdict_title,
        "verdict_subtitle": verdict_subtitle,
        "verdict_tone": verdict_tone,
        "confidence_label": confidence_label,
        "total_ties": total_ties,
        "win_share_a_pct": win_share_a_pct,
        "win_share_b_pct": win_share_b_pct,
        "win_ci_pct": win_ci_pct,
        "sign_test_p_fmt": _fmt_p(st.sign_test_p),
        "sign_test_p_clause": _fmt_p_clause(st.sign_test_p),
        "consistency_pct": round(st.position_consistency_rate * 100),
        "composite_a_fmt": f"{st.composite_mean_a:.2f}" if st.composite_mean_a is not None else "—",
        "composite_b_fmt": f"{st.composite_mean_b:.2f}" if st.composite_mean_b is not None else "—",
        "composite_delta_fmt": _fmt_delta(st.composite_delta),
        "composite_ci_fmt": (
            f"[{st.composite_ci_low:+.2f}, {st.composite_ci_high:+.2f}]"
            if st.composite_ci_low is not None and st.composite_ci_high is not None
            else "—"
        ),
        "composite_p_fmt": _fmt_p(st.composite_wilcoxon_p),
        "composite_p_clause": _fmt_p_clause(st.composite_wilcoxon_p),
        "significant_dims_count": sum(1 for d in dim_rows if d["significant"]),
        # -- Tables, charts, segments, personas --
        "dim_rows": dim_rows,
        "delta_svg_uri": delta_svg_uri,
        "segment_splits": segment_splits,
        "has_divergent_segments": has_divergent_segments,
        "persona_rows": persona_rows,
        "persona_cards": persona_cards,
        "persona_card_map": {c["id"]: c for c in persona_cards},
        "scoring_models": scoring_models,
        "model_counts": dict(model_counts),
        "mix_note": mix_note,
        "configured_pool": configured_pool,
        "trace_stats": _trace_stats(result),
    }
