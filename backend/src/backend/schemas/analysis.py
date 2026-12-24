from enum import Enum

from pydantic import BaseModel, Field, field_validator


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

    @field_validator("category", mode="before")
    @classmethod
    def normalize_category(cls, value: object) -> str:
        text = str(value or "").strip()
        if not text:
            return "Geral"
        return text[:100]

    @field_validator("description", "suggestion", mode="before")
    @classmethod
    def normalize_text_field(cls, value: object) -> str:
        text = str(value or "").strip()
        return text[:4000] if text else "Revisão recomendada."

    @field_validator("clause_text", mode="before")
    @classmethod
    def normalize_clause_text(cls, value: object) -> str:
        text = str(value or "").strip()
        return text[:10000]

    @field_validator("risk_level", "status", mode="before")
    @classmethod
    def normalize_enum_string(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("confidence", mode="before")
    @classmethod
    def clamp_confidence(cls, value: object) -> object:
        if isinstance(value, (int, float)):
            return max(0.0, min(1.0, float(value)))
        return value


class GeminiAnalysisResult(BaseModel):
    findings: list[AnalysisFinding] = Field(default_factory=list)
    disclaimer: str = "Análise assistiva, sujeita a revisão profissional."
