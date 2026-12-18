"""Application contracts (F2). All boundary objects round-trip through JSON."""

from datetime import datetime, timezone
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

# Stable version strings for prompts / pipeline / schemas.
PIPELINE_VERSION = "v0.2.0"
SCHEMA_VERSION = "v0.2.0"
MAX_PERSONAS = 25  # user-selectable panel size ceiling (schema-level bound)
MAX_QUESTIONS = 5  # per-run question cap (bank is larger; users pick a subset)
MAX_PROBE_TURNS = 5  # bounded diagnostic follow-up cap per persona session
PROMPT_VERSIONS = {
    "personas": "personas-v5",
    "extract_ad": "extract_ad-v2",
    "extract_banner": "extract_banner-v1",
    "extract_design": "extract_design-v1",
    "respond": "respond-v4",
    "synthesize": "synthesize-v1",
    "consistency": "consistency-v2",
    "critic": "critic-v1",
    "probe": "probe-v1",
    "pairwise": "pairwise-v1",
    "synthesize_ab": "synthesize_ab-v1",
    "probe_ab": "probe_ab-v1",
}

MediaKind = Literal["image", "banner", "design"]


class MediaInfo(BaseModel):
    """Server-stamped facts about the uploaded creative (never model-supplied)."""

    kind: MediaKind = "image"
    mime: str = ""
    checksum: str = ""
    width: int = 0
    height: int = 0
    bytes: int = 0

Rating = Annotated[int, Field(ge=1, le=5)]
Confidence = Annotated[int, Field(ge=0, le=100)]

SupportedImageMime = Literal["image/jpeg", "image/png"]

QuestionId = Literal[
    "attention", "clarity", "relevance", "credibility", "action_intent",
    "brand_salience", "distinctiveness", "emotional_response", "memorability",
    "information_sufficiency",
]

PersuasionStrategy = Literal[
    "emotional_appeal",
    "logical_evidence",
    "authority",
    "social_proof",
    "scarcity_urgency",
    "value_price",
    "identity_aspiration",
    "humor",
    "fear_loss_avoidance",
    "other",
    "unclear",
]

TerminalStatus = Literal[
    "complete",
    "complete_with_warnings",
    "complete_high_disagreement",
    "insufficient_evidence",
    "persona_invalid",
    "extraction_invalid",
    "budget_exhausted",
    "pipeline_error",
]

UNKNOWN = "unknown"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _nonempty_str_list(v: Optional[list[str]], *, max_items: int, max_len: int, name: str) -> list[str]:
    items = [s.strip() for s in (v or []) if s and s.strip()]
    if len(items) > max_items:
        raise ValueError(f"{name}: at most {max_items} items")
    for s in items:
        if len(s) > max_len:
            raise ValueError(f"{name}: item over {max_len} chars")
    # normalize: dedupe preserving order
    seen: set[str] = set()
    out: list[str] = []
    for s in items:
        key = s.lower()
        if key not in seen:
            seen.add(key)
            out.append(s)
    return out


class AudienceBrief(BaseModel):
    """User-supplied evidence. Optional fields stay None (missing), never invented."""

    product_description: str = Field(min_length=1, max_length=2000)
    campaign_objective: str = Field(min_length=1, max_length=1000)
    age_min: int = Field(ge=13, le=100)
    age_max: int = Field(ge=13, le=100)
    location: str = Field(min_length=1, max_length=200)
    interests: list[str] = Field(default_factory=list)
    pain_points: list[str] = Field(default_factory=list)
    category_familiarity: Literal["new", "casual", "regular", "expert"] = "casual"
    gender_constraint: Optional[str] = Field(default=None, max_length=100)
    price_sensitivity: Optional[Literal["low", "medium", "high"]] = None
    brand_familiarity: Optional[Literal["unaware", "aware", "customer", "loyal"]] = None

    @model_validator(mode="after")
    def _check_ranges(self):
        if self.age_min > self.age_max:
            raise ValueError("age_min must be <= age_max")
        return self

    @field_validator("interests", "pain_points", mode="before")
    @classmethod
    def _normalize_lists(cls, v):
        if isinstance(v, str):  # accept comma-separated form input
            v = [p.strip() for p in v.split(",")]
        return _nonempty_str_list(v, max_items=20, max_len=200, name="list field")

    @field_validator("product_description", "campaign_objective", "location", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class InferredAttribute(BaseModel):
    field: str = Field(min_length=1, max_length=100)
    value: str = Field(min_length=1, max_length=500)
    basis: str = Field(min_length=1, max_length=500)


class PersonaDemographics(BaseModel):
    """Constrained demographics only. No sensitive attributes by construction."""

    age: int = Field(ge=13, le=100)
    location: str = Field(min_length=1, max_length=200)
    gender: Optional[str] = Field(default=None, max_length=100)


class Persona(BaseModel):
    """A coverage-panel respondent. Specificity is behavioural + evidence-grounded.

    The fields added after `stance` make a persona *decision-relevant* (situation,
    job-to-be-done, current alternative, objections, proof needs, switching cost)
    rather than decorative. They are inferred with a basis or traced to the brief —
    never identity trivia, and never sensitive attributes.
    """

    id: str = Field(min_length=1, max_length=64)
    segment: str = Field(min_length=1, max_length=200)
    demographics: PersonaDemographics
    needs: list[str] = Field(default_factory=list)
    pain_emphasis: str = Field(min_length=1, max_length=500)
    interest_emphasis: str = Field(min_length=1, max_length=500)
    category_familiarity: Literal["new", "casual", "regular", "expert"] = "casual"
    price_sensitivity: Optional[Literal["low", "medium", "high"]] = None
    brand_familiarity: Optional[Literal["unaware", "aware", "customer", "loyal"]] = None
    media_habits: str = Field(default="", max_length=500)
    decision_criteria: list[str] = Field(default_factory=list)
    communication_style: str = Field(default="", max_length=300)
    stance: Literal["skeptical", "neutral", "receptive"] = "neutral"
    # -- decision-relevant specificity (grounded inference; see personas prompt) --
    situation: str = Field(default="", max_length=300)
    job_to_be_done: str = Field(default="", max_length=300)
    current_solution: str = Field(default="", max_length=300)
    objections: list[str] = Field(default_factory=list, max_length=3)
    proof_needs: list[str] = Field(default_factory=list, max_length=3)
    switching_cost: Literal["low", "medium", "high"] = "medium"
    supplied_facts: list[str] = Field(default_factory=list)  # came from the user
    inferred_hypotheses: list[InferredAttribute] = Field(default_factory=list)
    uncertainty_notes: list[str] = Field(default_factory=list)


class PersonaSet(BaseModel):
    # +5 overshoot buffer: models occasionally emit an extra persona;
    # generate_personas trims deterministically to the requested n.
    personas: list[Persona] = Field(min_length=1, max_length=MAX_PERSONAS + 5)
    coverage_label: Literal["coverage_panel", "representative_sample"] = "coverage_panel"

    @field_validator("personas", mode="after")
    @classmethod
    def _unique_ids(cls, v: list[Persona]):
        ids = [p.id for p in v]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate persona ids")
        return v


class AdObservation(BaseModel):
    """What is visible. Non-unknown values require evidence."""

    id: str = Field(min_length=1, max_length=64)
    field: str = Field(min_length=1, max_length=100)
    value: Optional[str] = Field(default=None, max_length=2000)
    evidence_quote: Optional[str] = Field(default=None, max_length=1000)
    region: Optional[str] = Field(default=None, max_length=100)  # coarse, e.g. top-left
    confidence: Confidence = 50

    @model_validator(mode="after")
    def _evidence_required(self):
        if self.value not in (None, "", UNKNOWN) and not self.evidence_quote:
            raise ValueError(f"observation {self.id}: non-unknown value requires evidence_quote")
        return self


class AdInterpretation(BaseModel):
    """What the model thinks it means. Never stored in observations."""

    id: str = Field(min_length=1, max_length=64)
    aspect: str = Field(min_length=1, max_length=100)
    value: str = Field(min_length=1, max_length=2000)
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Confidence = 50


class AdExtraction(BaseModel):
    observations: list[AdObservation] = Field(min_length=1)
    interpretations: list[AdInterpretation] = Field(default_factory=list)
    persuasion_strategies: list[PersuasionStrategy] = Field(default_factory=list)
    # Model never supplies these: extract_ad() stamps verified values
    # server-side after the call; empty defaults keep the schema honest.
    media_checksum: str = Field(default="", max_length=128)
    mime: Optional[SupportedImageMime] = None

    @field_validator("observations", mode="after")
    @classmethod
    def _unique_obs_ids(cls, v: list[AdObservation]):
        ids = [o.id for o in v]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate observation ids")
        return v

    @model_validator(mode="after")
    def _evidence_refs_valid(self):
        known = {o.id for o in self.observations}
        for interp in self.interpretations:
            for eid in interp.evidence_ids:
                if eid not in known:
                    raise ValueError(f"interpretation {interp.id}: unknown evidence id {eid}")
        return self


class SurveyQuestion(BaseModel):
    id: QuestionId
    text: str = Field(min_length=1, max_length=500)
    rubric: dict[int, str]  # behavioral anchor per point 1..5
    allow_nei: bool = True

    @field_validator("rubric", mode="after")
    @classmethod
    def _full_rubric(cls, v: dict[int, str]):
        if set(v.keys()) != {1, 2, 3, 4, 5}:
            raise ValueError("rubric must define anchors for 1..5")
        return v


class PersonaAnswer(BaseModel):
    question_id: QuestionId
    rating: Optional[Rating] = None
    not_enough_information: bool = False
    # min_length=0: NEI answers legitimately carry no rationale; the
    # report renders an em-dash for empty explanations.
    explanation: str = Field(default="", max_length=2000)
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Confidence = 50

    @model_validator(mode="before")
    @classmethod
    def _drop_rating_on_nei(cls, data):
        # Models keep the rating alongside not_enough_information; NEI means no
        # rating, so normalize instead of bouncing to the repair loop.
        if isinstance(data, dict) and data.get("not_enough_information") and data.get("rating") is not None:
            data = {**data, "rating": None}
        return data

    @model_validator(mode="after")
    def _rating_or_nei(self):
        # NEI is distinguishable from a low rating.
        if self.not_enough_information and self.rating is not None:
            raise ValueError("not_enough_information answers must not carry a rating")
        if not self.not_enough_information and self.rating is None:
            raise ValueError("rating required unless not_enough_information")
        return self


class PersonaResponse(BaseModel):
    persona_id: str = Field(min_length=1, max_length=64)
    answers: list[PersonaAnswer] = Field(min_length=1)
    model: Optional[str] = None  # which model answered (pool rotation); None = legacy/unknown

    @field_validator("answers", mode="after")
    @classmethod
    def _unique_questions(cls, v: list[PersonaAnswer]):
        ids = [a.question_id for a in v]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate answers for a question")
        return v


class QuestionScore(BaseModel):
    question_id: QuestionId
    count: int = Field(ge=0)
    mean: Optional[float] = None
    median: Optional[float] = None
    stdev: Optional[float] = None
    distribution: dict[int, int] = Field(default_factory=dict)
    disagreement: bool = False


class ScoreSummary(BaseModel):
    per_question: list[QuestionScore] = Field(default_factory=list)
    overall_mean: Optional[float] = None
    valid_responses: int = 0
    missing_responses: int = 0


class Theme(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    sentiment: Literal["positive", "negative", "mixed", "minority"] = "mixed"
    persona_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    summary: str = Field(min_length=1, max_length=2000)


class CallRecord(BaseModel):
    stage: str
    model: str
    prompt_version: str
    latency_ms: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    retries: int = 0
    timestamp: datetime = Field(default_factory=_utcnow)


class EvaluationTrace(BaseModel):
    evaluation_id: str
    pipeline_version: str = PIPELINE_VERSION
    schema_version: str = SCHEMA_VERSION
    model: str
    prompt_versions: dict[str, str] = Field(default_factory=lambda: dict(PROMPT_VERSIONS))
    prompt_hashes: dict[str, str] = Field(default_factory=dict)
    code_revision: str = "unknown"
    states: list[str] = Field(default_factory=list)
    calls: list[CallRecord] = Field(default_factory=list)
    repairs: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=_utcnow)
    finished_at: Optional[datetime] = None


class EvaluationResult(BaseModel):
    evaluation_id: str
    status: TerminalStatus
    # Optional: runs stored before multi-format support have no media block.
    media: Optional[MediaInfo] = None
    brief: Optional[AudienceBrief] = None
    personas: Optional[PersonaSet] = None
    extraction: Optional[AdExtraction] = None
    responses: list[PersonaResponse] = Field(default_factory=list)
    scores: ScoreSummary = Field(default_factory=ScoreSummary)
    themes: list[Theme] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    uncertainty: list[str] = Field(default_factory=list)
    trace: EvaluationTrace


# ---------------------------------------------------------------- bounded persona probe

StanceShift = Literal["unchanged", "slightly_more_open", "more_skeptical"]


class ProbeTurn(BaseModel):
    role: Literal["user", "persona"]
    content: str = Field(min_length=1, max_length=1500)


class ProbeRequest(BaseModel):
    persona_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=500)
    history: list[ProbeTurn] = Field(default_factory=list, max_length=MAX_PROBE_TURNS * 2)

    @field_validator("persona_id", "message", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class ProbeReply(BaseModel):
    """Structured LLM output for a single diagnostic probe turn."""

    reply: str = Field(min_length=1, max_length=1500)
    cited_evidence_ids: list[str] = Field(default_factory=list, max_length=10)
    persona_driver: str = Field(default="", max_length=200)
    stance_shift: StanceShift = "unchanged"


class ProbeResponse(ProbeReply):
    """API response returned to the UI (adds turn accounting + model receipt)."""

    turn_number: int = Field(ge=1, le=MAX_PROBE_TURNS)
    turns_remaining: int = Field(ge=0, le=MAX_PROBE_TURNS)
    model: str = Field(min_length=1, max_length=200)


# ---------------------------------------------------------------- synthetic A/B test

PairwiseChoice = Literal["option_1", "option_2", "tie"]
ABWinner = Literal["A", "B", "tie"]
ABVerdict = Literal["clear_leader", "directional_lean", "inconclusive"]
ABConfidenceTier = Literal["high", "moderate", "low"]


class PairwisePassVote(BaseModel):
    """Single blinded head-to-head comparison pass (Option 1 vs Option 2)."""

    choice: PairwiseChoice
    rationale: str = Field(min_length=1, max_length=1500)
    winning_evidence_ids: list[str] = Field(default_factory=list, max_length=12)
    confidence: Confidence = 50


class PairwisePersonaOutcome(BaseModel):
    """Resolved within-subject pairwise choice for one persona (after position-swap check)."""

    persona_id: str = Field(min_length=1, max_length=64)
    model: Optional[str] = None
    pass_ab_choice: Optional[ABWinner] = None
    pass_ba_choice: Optional[ABWinner] = None
    resolved_choice: ABWinner = "tie"
    position_consistent: bool = True
    rationale: str = Field(default="", max_length=2000)
    winning_evidence_ids: list[str] = Field(default_factory=list)
    confidence: Confidence = 50


class ABDimensionComparison(BaseModel):
    """Exact small-sample paired comparison on one rubric dimension (delta = B - A)."""

    question_id: QuestionId
    n_paired: int = Field(ge=0)
    mean_a: Optional[float] = None
    mean_b: Optional[float] = None
    mean_delta: Optional[float] = None
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None
    wilcoxon_w: Optional[float] = None
    wilcoxon_p: Optional[float] = None
    holm_p: Optional[float] = None
    effect_size_r: Optional[float] = None
    significant: bool = False
    winner: ABWinner = "tie"


class ABStats(BaseModel):
    """Deterministic statistical summary computed in Python before synthesis runs."""

    panel_size: int = 0
    wins_a: int = 0
    wins_b: int = 0
    true_ties: int = 0
    position_flipped_ties: int = 0
    decisive_n: int = 0
    win_rate_b: Optional[float] = None
    win_rate_b_ci_low: Optional[float] = None
    win_rate_b_ci_high: Optional[float] = None
    sign_test_p: float = 1.0
    position_consistency_rate: float = 1.0
    composite_mean_a: Optional[float] = None
    composite_mean_b: Optional[float] = None
    composite_delta: Optional[float] = None
    composite_ci_low: Optional[float] = None
    composite_ci_high: Optional[float] = None
    composite_wilcoxon_p: Optional[float] = None
    composite_effect_r: Optional[float] = None
    per_dimension: list[ABDimensionComparison] = Field(default_factory=list)
    verdict: ABVerdict = "inconclusive"
    winner: ABWinner = "tie"
    confidence_tier: ABConfidenceTier = "low"
    low_power_warning: bool = False


class ABSynthesisOutput(BaseModel):
    """Comparative narrative synthesis (text only — never alters numeric stats)."""

    winner_reasons: list[str] = Field(default_factory=list)
    loser_strengths: list[str] = Field(default_factory=list)
    segment_notes: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class ABTestResult(BaseModel):
    evaluation_id: str
    experiment_type: Literal["ab_test"] = "ab_test"
    status: TerminalStatus
    label_a: str = Field(default="Creative A", max_length=80)
    label_b: str = Field(default="Creative B", max_length=80)
    swap_debias: bool = True
    media_a: Optional[MediaInfo] = None
    media_b: Optional[MediaInfo] = None
    brief: Optional[AudienceBrief] = None
    personas: Optional[PersonaSet] = None
    extraction_a: Optional[AdExtraction] = None
    extraction_b: Optional[AdExtraction] = None
    responses_a: list[PersonaResponse] = Field(default_factory=list)
    responses_b: list[PersonaResponse] = Field(default_factory=list)
    scores_a: ScoreSummary = Field(default_factory=ScoreSummary)
    scores_b: ScoreSummary = Field(default_factory=ScoreSummary)
    pairwise: list[PairwisePersonaOutcome] = Field(default_factory=list)
    stats: ABStats = Field(default_factory=ABStats)
    synthesis: ABSynthesisOutput = Field(default_factory=ABSynthesisOutput)
    uncertainty: list[str] = Field(default_factory=list)
    trace: EvaluationTrace
