import hashlib
import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.security import current_active_user, current_superuser
from ..db.session import get_db_session
from ..models.legal_knowledge import (
    KnowledgeChunk,
    KnowledgeDocument,
    KnowledgeDocumentStatus,
    KnowledgeVersion,
)
from ..models.user import User
from ..modules.rag.retrieval import (
    lexical_score,
    normalize_lexical,
    split_knowledge_text,
)
from ..schemas.legal_knowledge import (
    KnowledgeDocumentCreate,
    KnowledgeSearchRequest,
    KnowledgeSearchResult,
)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def ingest_knowledge_document(
    payload: KnowledgeDocumentCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(current_superuser)],
) -> dict[str, str]:
    if (
        payload.effective_to is not None
        and payload.effective_to < payload.effective_from
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid effective date range",
        )

    document = KnowledgeDocument(
        jurisdiction=payload.jurisdiction.upper(),
        issuer=payload.issuer,
        norm_type=payload.norm_type,
        norm_identifier=payload.norm_identifier,
        title=payload.title,
        canonical_url=str(payload.canonical_url),
        status=KnowledgeDocumentStatus.DRAFT,
    )
    session.add(document)
    await session.flush()

    source_checksum = hashlib.sha256(payload.text.encode("utf-8")).hexdigest()
    version = KnowledgeVersion(
        knowledge_document_id=document.id,
        version_label=payload.version_label,
        publication_date=payload.publication_date,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
        source_checksum=source_checksum,
        status=KnowledgeDocumentStatus.DRAFT,
    )
    session.add(version)
    await session.flush()

    chunks = split_knowledge_text(payload.text)
    for index, chunk_text in enumerate(chunks):
        session.add(
            KnowledgeChunk(
                knowledge_document_id=document.id,
                knowledge_version_id=version.id,
                chunk_index=index,
                text=chunk_text,
                article_label=None,
                category=None,
                lexical_text=normalize_lexical(chunk_text),
                embedding_status="pending",
            )
        )

    await session.commit()
    return {
        "document_id": str(document.id),
        "version_id": str(version.id),
        "chunk_count": str(len(chunks)),
    }


@router.post("/documents/{document_id}/publish", status_code=status.HTTP_200_OK)
async def publish_knowledge_document(
    document_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(current_superuser)],
) -> dict[str, str]:
    document = await session.get(KnowledgeDocument, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge document not found"
        )

    document.status = KnowledgeDocumentStatus.PUBLISHED
    versions = (
        (
            await session.execute(
                select(KnowledgeVersion).where(
                    KnowledgeVersion.knowledge_document_id == document_id
                )
            )
        )
        .scalars()
        .all()
    )
    for version in versions:
        version.status = KnowledgeDocumentStatus.PUBLISHED

    await session.commit()
    return {"document_id": str(document_id), "status": "published"}


@router.post("/search", response_model=list[KnowledgeSearchResult])
async def search_knowledge(
    payload: KnowledgeSearchRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(current_active_user)],
) -> list[KnowledgeSearchResult]:
    analysis_date = payload.analysis_date or date.today()

    result = await session.execute(
        select(KnowledgeChunk, KnowledgeDocument, KnowledgeVersion)
        .join(
            KnowledgeDocument,
            KnowledgeDocument.id == KnowledgeChunk.knowledge_document_id,
        )
        .join(
            KnowledgeVersion, KnowledgeVersion.id == KnowledgeChunk.knowledge_version_id
        )
        .where(
            KnowledgeDocument.status == KnowledgeDocumentStatus.PUBLISHED,
            KnowledgeVersion.status == KnowledgeDocumentStatus.PUBLISHED,
            KnowledgeDocument.jurisdiction == payload.jurisdiction.upper(),
            KnowledgeVersion.effective_from <= analysis_date,
        )
    )

    retrieved: list[KnowledgeSearchResult] = []
    for chunk, document, version in result.all():
        if version.effective_to is not None and version.effective_to < analysis_date:
            continue
        if (
            payload.category
            and (chunk.category or "").lower() != payload.category.lower()
        ):
            continue

        score = lexical_score(payload.query, chunk.text)
        if score <= 0:
            continue
        retrieved.append(
            KnowledgeSearchResult(
                chunk_id=chunk.id,
                document_id=document.id,
                norm_identifier=document.norm_identifier,
                title=document.title,
                canonical_url=document.canonical_url,
                text=chunk.text,
                article_label=chunk.article_label,
                score=score,
            )
        )

    retrieved.sort(key=lambda item: item.score, reverse=True)
    return retrieved[: payload.limit]
