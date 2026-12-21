import uuid
from datetime import date

from pydantic import BaseModel, Field, HttpUrl


class KnowledgeDocumentCreate(BaseModel):
    jurisdiction: str = Field(min_length=2, max_length=20)
    issuer: str = Field(min_length=2, max_length=200)
    norm_type: str = Field(min_length=2, max_length=100)
    norm_identifier: str = Field(min_length=2, max_length=200)
    title: str = Field(min_length=2, max_length=500)
    canonical_url: HttpUrl
    version_label: str = Field(min_length=1, max_length=100)
    publication_date: date
    effective_from: date
    effective_to: date | None = None
    text: str = Field(min_length=1)


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    jurisdiction: str = "BR"
    category: str | None = None
    analysis_date: date | None = None
    limit: int = Field(default=10, ge=1, le=50)


class KnowledgeSearchResult(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    norm_identifier: str
    title: str
    canonical_url: str
    text: str
    article_label: str | None
    score: float
