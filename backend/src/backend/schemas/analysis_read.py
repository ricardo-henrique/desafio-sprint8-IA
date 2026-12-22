import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from ..models.analysis import AnalysisStatus, FindingStatus, RiskLevel


class LegalReferenceRead(BaseModel):
    norm_identifier: str
    title: str
    canonical_url: str


class ContractAnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    contract_id: uuid.UUID
    status: AnalysisStatus
    disclaimer: str
    prompt_version: str
    created_at: datetime


class AnalysisFindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    clause_id: uuid.UUID
    page_number: int
    clause_text: str
    category: str
    description: str
    risk_level: RiskLevel
    status: FindingStatus
    confidence: float
    review_required: bool
    suggestion: str
    legal_references: list[LegalReferenceRead]


class AnalysisReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    analysis: ContractAnalysisRead
    findings: list[AnalysisFindingRead]
