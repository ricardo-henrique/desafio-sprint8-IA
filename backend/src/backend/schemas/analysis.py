from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class RiskLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class FindingStatus(str, Enum):
    IDENTIFIED = "identified"
    INDICATION = "indication"
    INCONCLUSIVE = "inconclusive"
    HUMAN_REVIEW_REQUIRED = "human_review_required"


class LegalReference(BaseModel):
    norm_identifier: str
    title: str
    canonical_url: str


class AnalysisFinding(BaseModel):
    clause_text: str = Field(max_length=10000)
    category: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=4000)
    risk_level: RiskLevel
    status: FindingStatus
    confidence: float = Field(ge=0.0, le=1.0)
    review_required: bool
    suggestion: str = Field(max_length=4000)
    references: list[LegalReference] = Field(default_factory=list)


class GeminiAnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    findings: list[AnalysisFinding] = Field(default_factory=list)
    disclaimer: str = "Análise assistiva, sujeita a revisão profissional."
