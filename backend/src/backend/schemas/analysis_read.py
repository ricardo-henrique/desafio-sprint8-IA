import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from ..models.analysis import AnalysisStatus, FindingStatus, RiskLevel


class ClauseRiskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    category: str
    description: str
    risk_level: RiskLevel
    status: FindingStatus
    confidence: float
    review_required: bool
    suggestion: str


class ContractAnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    contract_id: uuid.UUID
    status: AnalysisStatus
    disclaimer: str
    prompt_version: str
    created_at: datetime
