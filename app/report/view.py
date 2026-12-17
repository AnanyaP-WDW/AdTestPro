"""Report view model (A2/report). One pure builder feeds the web report and the PDF.

Every number the UI or the PDF shows is derived here, so the two surfaces cannot
disagree: both templates include the same partial and read the same dict.
"""

from __future__ import annotations

import os
from collections import Counter
from typing import Optional

from app.core.media import KIND_LABELS
from app.report.charts import distribution_svg, radar_svg

RATING_SCALE = 5

# Human-readable labels; raw ids stay in data attributes for tests/provenance.
STATUS_LABELS = {
    "complete": ("Complete", "ok"),
    "complete_with_warnings": ("Complete — with warnings", "warn"),
    "complete_high_disagreement": ("Complete — high disagreement", "warn"),
    "insufficient_evidence": ("Insufficient evidence", "warn"),
    "persona_invalid": ("Brief rejected", "danger"),
    "extraction_invalid": ("Ad could not be analyzed", "danger"),
    "budget_exhausted": ("Time budget exceeded", "danger"),
    "pipeline_error": ("Run failed", "danger"),
}
QUESTION_LABELS = {
    "attention": "Attention",
    "clarity": "Clarity",
    "relevance": "Relevance",
    "credibility": "Credibility",
    "action_intent": "Action intent",
    "brand_salience": "Brand salience",
    "distinctiveness": "Distinctiveness",
    "emotional_response": "Emotional response",
    "memorability": "Memorability",
    "information_sufficiency": "Information sufficiency",
}
QUESTION_TOOLTIPS = {
    "attention": "Stopping power: does the creative earn the first glance in a crowded feed?",
    "clarity": "Comprehension: can a buyer grasp what is offered and why it matters in seconds?",
    "relevance": "Audience fit: does this angle match the buyer's real pain points and situation?",
    "credibility": "Trust & proof: do the claims feel believable, or do skeptics want evidence?",
    "action_intent": "Next-step clarity: is the offer and CTA compelling? Directional signal — not real conversion rate.",
    "brand_salience": "Brand attribution: is it obvious which brand is advertising without squinting?",
    "distinctiveness": "Differentiation: does this stand out from generic competitors in the category?",
    "emotional_response": "Felt impact: does the creative spark genuine curiosity, relief, or desire?",
    "memorability": "Recall: will a buyer still remember the core hook tomorrow?",
    "information_sufficiency": "Decision readiness: does the ad give enough detail (offer, fit, price) to judge if it's for them?",
}
STANCE_ORDER = ["skeptical", "neutral", "receptive"]
FAMILIARITY_ORDER = ["new", "casual", "regular", "expert"]
SENTIMENT_ORDER = ["positive", "negative", "mixed", "minority"]


def _pct(n: int, total: int) -> float:
    return round(n / total * 100, 1) if total else 0.0


def _humanize(token: str) -> str:
    return str(token).replace("_", " ")


def _answer_index(result):
    """(persona_id, question_id) -> PersonaAnswer."""
    idx: dict[tuple[str, str], object] = {}
    for r in result.responses:
        for a in r.answers:
            idx[(r.persona_id, a.question_id)] = a
    return idx


def _composition(key: str, order: list[str], personas) -> dict:
    counts = Counter(getattr(p, key) for p in personas if getattr(p, key) is not None)
    rows = [{"key": k, "label": k, "count": counts.get(k, 0)} for k in order]
    for extra in sorted(set(counts) - set(order)):
        rows.append({"key": extra, "label": extra, "count": counts[extra]})
    total = sum(r["count"] for r in rows)
    for r in rows:
        r["pct"] = _pct(r["count"], total)
    return {"rows": rows, "total": total}


def _valid_rating(a) -> Optional[int]:
    if a is None or a.not_enough_information or a.rating is None:
        return None
    return a.rating


def _persona_means(persona_objs, answers, qids) -> dict[str, float]:
    """Per-persona mean over that persona's valid ratings (NEI/missing skipped)."""
    out: dict[str, float] = {}
    for p in persona_objs:
        vals = [r for q in qids if (r := _valid_rating(answers.get((p.id, q)))) is not None]
        if vals:
            out[p.id] = sum(vals) / len(vals)
    return out


def _slice(title: str, key: str, persona_objs, means: dict[str, float],
           order: Optional[list[str]] = None) -> Optional[dict]:
    """Group rated personas by one attribute; None when fewer than two groups."""
    groups: dict[str, list[str]] = {}
    for p in persona_objs:
        val = getattr(p, key, None)
        if val in (None, "") or p.id not in means:
            continue
        groups.setdefault(str(val), []).append(p.id)
    if len(groups) < 2:
        return None
    keys = [k for k in (order or []) if k in groups] + sorted(k for k in groups if k not in (order or []))
    rows = []
    for k in keys:
        ids = groups[k]
        m = sum(means[i] for i in ids) / len(ids)
        rows.append({"label": k, "title": title, "count": len(ids), "mean": round(m, 2),
                     "mean_pct": round(m / RATING_SCALE * 100, 1),
                     "low_count": sum(1 for i in ids if means[i] < 3.0),
                     "persona_ids": ids})
    return {"title": title, "key": key, "rows": rows}


# Lowest dimension -> what kind of problem it usually signals for the buyer.
_LEAK_READS = {
    "relevance": ("Angle mismatch", "the panel understands the ad but doesn't see it as for them — "
                  "revisit which pain point or audience the creative leads with."),
    "credibility": ("Proof gap", "the message lands but isn't believed — add concrete proof "
                    "(numbers, reviews, guarantees) near the main claim."),
    "information_sufficiency": ("Proof gap", "buyers can't tell whether it's for them — "
                                "surface the missing detail (price, who it's for, how it works)."),
    "clarity": ("Message leak", "the core message is not landing — simplify the headline "
                "and make the offer readable at a glance."),
    "attention": ("Stopping-power leak", "the creative doesn't earn the glance — sharpen the "
                  "hook or visual contrast."),
    "brand_salience": ("Brand leak", "buyers may not remember who advertised — make the brand "
                       "visible earlier."),
    "distinctiveness": ("Sameness leak", "it reads like the category — lead with what only "
                        "this product does."),
    "memorability": ("Recall leak", "little sticks after viewing — anchor one memorable idea."),
    "emotional_response": ("Emotional flatness", "the ad informs but doesn't move — connect "
                           "the benefit to a felt moment."),
    "action_intent": ("Next-step gap", "the next step isn't compelling or clear — tighten the "
                      "CTA and offer. (Measures next-step clarity, not purchase conversion.)"),
}


def _audience_fit(persona_objs, answers, qids, dims, labels) -> dict:
    """Which buyer slices the ad fits vs. loses, computed from frozen ratings only."""
    means = _persona_means(persona_objs, answers, qids)
    slices = [s for s in (
        _slice("Stance", "stance", persona_objs, means, STANCE_ORDER),
        _slice("Price sensitivity", "price_sensitivity", persona_objs, means, ["low", "medium", "high"]),
        _slice("Pain point", "pain_emphasis", persona_objs, means),
        _slice("Interest", "interest_emphasis", persona_objs, means),
        _slice("Category familiarity", "category_familiarity", persona_objs, means, FAMILIARITY_ORDER),
    ) if s]
    pool = [r for s in slices for r in s["rows"] if r["count"] >= 2] or \
           [r for s in slices for r in s["rows"]]
    best = max(pool, key=lambda r: (r["mean"], r["count"])) if pool else None
    worst = min(pool, key=lambda r: (r["mean"], -r["count"])) if pool else None
    if best and worst and best["mean"] - worst["mean"] < 0.25:
        best = worst = None  # flat panel: no slice meaningfully differs

    stance = next((s for s in slices if s["key"] == "stance"), None)
    by_stance = {r["label"]: r for r in stance["rows"]} if stance else {}
    stance_gap = None
    if "receptive" in by_stance and "skeptical" in by_stance:
        stance_gap = round(by_stance["receptive"]["mean"] - by_stance["skeptical"]["mean"], 2)

    takeaways: list[str] = []
    rated = [d for d in dims if d["mean"] is not None]
    if rated:
        low = min(rated, key=lambda d: d["mean"])
        kind, why = _LEAK_READS.get(low["id"], ("Weakest dimension", "start fixes here."))
        takeaways.append(f"{kind}: {low['label']} is the weakest dimension ({low['mean']:.2f}) — {why}")
    if stance_gap is not None and stance_gap >= 1.0:
        takeaways.append(f"Skeptical buyers trail receptive ones by {stance_gap:.2f} points — "
                         "the ad persuades people already open to it; probe a skeptic to find "
                         "the missing proof.")
    if best and worst:
        takeaways.append(f"Strongest fit: {best['title'].lower()} “{best['label']}” "
                         f"({best['mean']:.2f}). Highest friction: {worst['title'].lower()} "
                         f"“{worst['label']}” ({worst['mean']:.2f}).")
    probe_target = None
    if worst:
        probe_target = min(worst["persona_ids"], key=lambda i: means.get(i, 5.0))
    elif means:
        probe_target = min(means, key=means.get)
    return {"slices": slices, "best": best, "worst": worst, "stance_gap": stance_gap,
            "takeaways": takeaways, "probe_target": probe_target,
            "persona_means": {k: round(v, 2) for k, v in means.items()}}


def _top_items(personas, attr: str, limit: int = 4) -> list[dict]:
    """Rank recurring free-text items (objections / proof needs) across personas."""
    seen: dict[str, dict] = {}
    for p in personas:
        for raw in getattr(p, attr, None) or []:
            text = str(raw).strip()
            if not text:
                continue
            key = text.lower().rstrip(".")
            row = seen.setdefault(key, {"text": text, "count": 0, "persona_ids": []})
            if p.id not in row["persona_ids"]:
                row["count"] += 1
                row["persona_ids"].append(p.id)
    return sorted(seen.values(), key=lambda r: (-r["count"], r["text"]))[:limit]


def _friction(result, dims, persona_objs, answers, qids) -> dict:
    """Message & proof leaks: missing creative essentials, NEI, low-scorer objections."""
    missing = []
    if result.extraction:
        for o in result.extraction.observations:
            if o.value in (None, "", "unknown"):
                missing.append({"id": o.id, "field": _humanize(o.field)})
    nei_dims = [{"label": d["label"], "nei": d["nei"]} for d in dims if d["nei"]]
    low_scorers = [p for p in persona_objs
                   if any((r := _valid_rating(answers.get((p.id, q)))) is not None and r <= 3
                          for q in qids)]
    rated = [d for d in dims if d["mean"] is not None]
    gap = None
    if len(rated) >= 2:
        gap = round(max(d["mean"] for d in rated) - min(d["mean"] for d in rated), 2)
    return {"missing": missing, "nei_dims": nei_dims, "low_scorer_count": len(low_scorers),
            "objections": _top_items(low_scorers, "objections"),
            "proof_needs": _top_items(low_scorers, "proof_needs"),
            "dim_gap": gap,
            "has_any": bool(missing or nei_dims or low_scorers)}


def _persona_cards(persona_objs, answers, qids, labels, means) -> list[dict]:
    """Compact, JSON-safe persona snapshot for profiles and the probe drawer."""
    cards = []
    for p in persona_objs:
        ans = []
        for q in qids:
            a = answers.get((p.id, q))
            if a is None:
                continue
            ans.append({"question_id": q, "label": labels.get(q, q),
                        "rating": _valid_rating(a), "explanation": a.explanation})
        cards.append({
            "id": p.id, "segment": p.segment, "stance": p.stance,
            "price_sensitivity": p.price_sensitivity,
            "category_familiarity": p.category_familiarity,
            "situation": p.situation, "job_to_be_done": p.job_to_be_done,
            "current_solution": p.current_solution, "objections": list(p.objections),
            "proof_needs": list(p.proof_needs), "switching_cost": p.switching_cost,
            "mean": means.get(p.id), "answers": ans,
        })
    return cards


def _trace_stats(result) -> dict:
    calls = result.trace.calls
    try:
        from app.core.pipeline import estimate_cost_usd
        cost = estimate_cost_usd(result.trace)
    except Exception:  # pragma: no cover - cost estimate is best-effort
        cost = 0.0
    return {
        "calls": len(calls),
        "input_tokens": sum(c.input_tokens for c in calls),
        "output_tokens": sum(c.output_tokens for c in calls),
        "latency_ms": sum(c.latency_ms for c in calls),
        "cost_usd": cost,
    }


def build_report_view(result, question_ids: Optional[list[str]] = None) -> dict:
    """Derive every datum the report (UI + PDF) renders."""
    labels = QUESTION_LABELS
    qids = list(question_ids or [q.question_id for q in result.scores.per_question])
    persona_objs = list(result.personas.personas) if result.personas else []
    answers = _answer_index(result)

    # -- dimensions + distributions --
    dims: list[dict] = []
    for q in result.scores.per_question:
        dist = {int(k): int(v) for k, v in (q.distribution or {}).items()}
        counts = [dist.get(k, 0) for k in range(1, RATING_SCALE + 1)]
        total = sum(counts)
        nei = sum(1 for p in persona_objs
                  if (a := answers.get((p.id, q.question_id))) is not None
                  and (a.not_enough_information or a.rating is None))
        mean_pct = round((q.mean or 0) / RATING_SCALE * 100, 1)
        sd_pct = round((q.stdev or 0) / RATING_SCALE * 100, 1)
        sd_left = max(round(mean_pct - sd_pct / 2, 1), 0.0)
        dims.append({
            "id": q.question_id,
            "label": labels.get(q.question_id, q.question_id),
            "mean": q.mean, "median": q.median, "stdev": q.stdev,
            "count": q.count, "disagreement": q.disagreement,
            "distribution": counts,
            "dist_pct": [_pct(c, total) for c in counts],
            "dist_total": total,
            "dist_uri": distribution_svg(
                labels.get(q.question_id, q.question_id), counts, q.mean,
                disagreement=q.disagreement,
            ),
            "nei": nei,
            "mean_pct": mean_pct,
            "sd_left": sd_left,
            "sd_width": min(sd_pct, round(100 - sd_left, 1)),
            "is_mode": [c == max(counts) and c > 0 for c in counts] if total else [False] * 5,
        })

    rated = [q for q in result.scores.per_question if q.mean is not None]
    highest = max(rated, key=lambda q: q.mean) if rated else None
    lowest = min(rated, key=lambda q: q.mean) if rated else None

    # -- persona x dimension heatmap --
    heat_rows = []
    for p in persona_objs:
        cells = []
        for qid in qids:
            a = answers.get((p.id, qid))
            if a is None:
                cells.append({"rating": None, "nei": True, "missing": True})
            else:
                nei = a.not_enough_information or a.rating is None
                cells.append({"rating": a.rating, "nei": nei, "missing": False})
        heat_rows.append({"id": p.id, "segment": p.segment, "stance": p.stance,
                          "cells": cells})

    # -- composition --
    composition = {
        "stance": _composition("stance", STANCE_ORDER, persona_objs),
        "familiarity": _composition("category_familiarity", FAMILIARITY_ORDER, persona_objs),
        "price": _composition("price_sensitivity", ["low", "medium", "high"], persona_objs),
        "brand": _composition("brand_familiarity",
                              ["unaware", "aware", "customer", "loyal"], persona_objs),
    }

    # -- themes / persuasion / models / evidence --
    theme_counts = Counter(t.sentiment for t in result.themes)
    theme_total = sum(theme_counts.values())
    theme_rows = [{"key": s, "label": s, "count": theme_counts.get(s, 0),
                   "pct": _pct(theme_counts.get(s, 0), theme_total)}
                  for s in SENTIMENT_ORDER]

    strategy_counts = Counter(result.extraction.persuasion_strategies) if result.extraction else Counter()
    strategy_rows = [{"key": k, "label": _humanize(k), "count": v}
                     for k, v in sorted(strategy_counts.items(), key=lambda kv: (-kv[1], kv[0]))]

    model_counts = Counter(r.model for r in result.responses if r.model)
    model_rows = [{"key": k, "label": k, "count": v}
                  for k, v in sorted(model_counts.items(), key=lambda kv: (-kv[1], kv[0]))]

    confidence_rows = []
    if result.extraction:
        for o in result.extraction.observations:
            confidence_rows.append({"id": o.id, "field": _humanize(o.field),
                                    "value": o.value, "confidence": o.confidence})

    # -- radar (needs >=3 rated dimensions) --
    radar_uri = radar_svg([d["label"] for d in dims], [d["mean"] for d in dims])

    # -- debias receipt --
    from app.core.settings import VENDOR_NAMES, pool_vendors  # local: avoid import churn
    scoring_models: list[str] = []
    for c in result.trace.calls:
        if c.stage == "respond" and c.model not in scoring_models:
            scoring_models.append(c.model)
    extraction_models = [c.model for c in result.trace.calls if c.stage == "extraction"][:1]
    vendors = pool_vendors(scoring_models)
    vendor_txt = ", ".join(VENDOR_NAMES.get(v, v) for v in vendors) if vendors else "—"
    mix_note = None
    if scoring_models:
        mix_note = (f"Scored by {len(scoring_models)} model(s) across {len(vendors)} "
                    f"vendor(s) [{vendor_txt}]")
        if len(vendors) == 1:
            mix_note += " — single-family pool, family bias not hedged"
    # Configured scoring pool: shown when a run ended before the respond stage, so
    # it's clear the pool exists and rotation applies at scoring.
    configured_pool = [m.strip() for m in os.getenv("ADTESTPRO_MODELS", "").split(",")
                       if m.strip()]

    # Creative facts are server-stamped; older stored runs have no media block.
    media = getattr(result, "media", None)
    media_kind = media.kind if media else "image"
    media_dims = f"{media.width}×{media.height} px" if media and media.width else None

    fit = _audience_fit(persona_objs, answers, qids, dims, labels)
    friction = _friction(result, dims, persona_objs, answers, qids)
    persona_cards = _persona_cards(persona_objs, answers, qids, labels, fit["persona_means"])

    obs_ids = {o.id for o in result.extraction.observations} if result.extraction else set()
    response_map = {r.persona_id: r.answers for r in result.responses}
    response_models = {r.persona_id: r.model for r in result.responses}
    stance_counts = Counter(p.stance for p in persona_objs)
    fam_counts = Counter(p.category_familiarity for p in persona_objs)

    return {
        "result": result,
        "media_kind": media_kind,
        "media_label": KIND_LABELS.get(media_kind, "Image ad"),
        "media_dims": media_dims,
        "status_label": STATUS_LABELS.get(result.status, (result.status, "warn"))[0],
        "status_kind": STATUS_LABELS.get(result.status, (result.status, "warn"))[1],
        "q_labels": labels,
        "q_tooltips": QUESTION_TOOLTIPS,
        "q_texts": {},
        "selected_labels": [labels.get(q, q) for q in qids],
        "question_ids": qids,
        "obs_ids": obs_ids,
        "response_map": response_map,
        "response_models": response_models,
        "panel_size": len(persona_objs),
        "persona_count": len(persona_objs),
        "highest": highest,
        "lowest": lowest,
        "stance_counts": dict(stance_counts),
        "fam_counts": dict(fam_counts),
        "scoring_models": scoring_models,
        "extraction_models": extraction_models,
        "mix_note": mix_note,
        "configured_pool": configured_pool,
        "show_configured_pool": (not scoring_models) and bool(configured_pool),
        # -- visual report --
        "dims": dims,
        "has_ratings": bool(rated),
        "overall_mean": result.scores.overall_mean,
        "valid_responses": result.scores.valid_responses,
        "missing_responses": result.scores.missing_responses,
        "disagreement_count": sum(1 for q in result.scores.per_question if q.disagreement),
        "heatmap": {"cols": [labels.get(q, q) for q in qids], "rows": heat_rows},
        "composition": composition,
        "theme_rows": theme_rows,
        "theme_total": theme_total,
        "strategy_rows": strategy_rows,
        "model_rows": model_rows,
        "model_max": max((r["count"] for r in model_rows), default=0),
        "show_model_mix": len(model_rows) >= 2,
        "confidence_rows": confidence_rows,
        "show_confidence": bool(confidence_rows),
        "radar_uri": radar_uri,
        "trace_stats": _trace_stats(result),
        # -- buyer-fit diagnostics (deterministic; same on web + PDF) --
        "fit": fit,
        "friction": friction,
        "persona_cards": persona_cards,
        "persona_card_map": {c["id"]: c for c in persona_cards},
    }
