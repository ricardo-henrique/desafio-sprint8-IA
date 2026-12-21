import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from ..models.document import DocumentStatus


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    contract_id: uuid.UUID
    uploaded_by_id: uuid.UUID
    original_filename: str
    content_type: str
    byte_size: int
    sha256: str
    page_count: int | None
    status: DocumentStatus
    created_at: datetime
