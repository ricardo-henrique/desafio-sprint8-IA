import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from ..models.contract import ContractStatus


class ContractCreate(BaseModel):
    title: str = Field(min_length=2, max_length=300)


class ContractRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_by_id: uuid.UUID
    title: str
    status: ContractStatus
    created_at: datetime
    updated_at: datetime
