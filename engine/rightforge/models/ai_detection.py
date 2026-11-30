"""Pydantic models for composite AI detection scoring."""

from pydantic import BaseModel, Field


class AISignal(BaseModel):
    """Individual signal contributing to the composite AI detection score."""

    name: str = Field(..., description="Human-readable signal name")
    raw_value: float = Field(..., description="Raw metric value observed in the text")
    sub_score: float = Field(
        ..., ge=0.0, le=1.0,
        description="Normalized signal score (0.0 = human-like, 1.0 = AI-like)",
    )
    weight: float = Field(..., description="Weight of this signal in the composite score")
    description: str = Field(..., description="Explanation of what this signal measures")


class SentenceAIScore(BaseModel):
    """Sentence-level AI likelihood score and triggered diagnostic reasons."""

    sentence_index: int = Field(..., description="0-based index of the sentence")
    text: str = Field(..., description="Original sentence text")
    word_count: int = Field(..., description="Token count of the sentence")
    ai_score: float = Field(..., ge=0.0, le=1.0, description="Estimated AI risk for this sentence")
    reasons: list[str] = Field(default_factory=list, description="Specific markers or patterns detected")


class AIDetectionReport(BaseModel):
    """Composite AI detection probability report."""

    ai_score: float = Field(
        ..., ge=0.0, le=1.0,
        description="Composite AI probability (0.0 = definitely human, 1.0 = definitely AI)",
    )
    ai_score_percent: int = Field(
        ..., ge=0, le=100,
        description="AI probability as integer percentage",
    )
    verdict: str = Field(..., description="Human-readable verdict: Likely Human, Mixed / Uncertain, or Likely AI")
    confidence: str = Field(..., description="Confidence level: low, medium, or high")
    signals: list[AISignal] = Field(default_factory=list, description="Individual signal breakdown")
    summary: str = Field(..., description="Human-readable explanation of the analysis")
    matched_words: list[str] = Field(default_factory=list, description="Detected LLM hallmark words")
    matched_phrases: list[str] = Field(default_factory=list, description="Detected LLM cliché phrases")
    matched_starters: list[str] = Field(default_factory=list, description="Detected rigid transition starters")
    sentence_scores: list[SentenceAIScore] = Field(
        default_factory=list, description="Per-sentence AI risk scores for inline highlighting"
    )
