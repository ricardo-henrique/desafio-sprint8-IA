import uuid
from datetime import datetime

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from ..models.contract import ContractStatus

ContractTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=300),
]


class ContractCreate(BaseModel):
    title: ContractTitle


class ContractUpdate(BaseModel):
    title: ContractTitle


class ContractRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_by_id: uuid.UUID
    title: str
    status: ContractStatus
    created_at: datetime
    updated_at: datetime
