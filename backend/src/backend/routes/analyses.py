import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..api.dependencies.tenant import require_membership
from ..core.config import get_settings
from ..core.security import current_active_user
from ..db.session import get_db_session
from ..integrations.gemini import GeminiAnalysisClient
from ..models.analysis import (
    AnalysisStatus,
    ClauseRisk,
    ContractAnalysis,
    ContractClause,
    FindingStatus,
    RiskLevel,
)
from ..models.document import Document
from ..models.document_page import DocumentPage
from ..models.legal_knowledge import (
    KnowledgeChunk,
    KnowledgeDocument,
    KnowledgeVersion,
)
from ..models.organization import Membership, MembershipRole
from ..models.user import User
from ..modules.anonymization import Pseudonymizer
from ..modules.rag.retrieval import lexical_score
from ..schemas.analysis import LegalReference
from ..schemas.analysis_read import ContractAnalysisRead

router = APIRouter(
    prefix="/organizations/{organization_id}/contracts/{contract_id}/analyses",
    tags=["analyses"],
)


def require_edit_role(membership: Membership) -> None:
    if membership.role not in {
        MembershipRole.OWNER,
        MembershipRole.ADMIN,
        MembershipRole.MEMBER,
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient organization permission",
        )


@router.post(
    "", response_model=ContractAnalysisRead, status_code=status.HTTP_201_CREATED
)
async def create_analysis(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    membership: Annotated[Membership, Depends(require_membership)],
    user: Annotated[User, Depends(current_active_user)],
) -> ContractAnalysis:
    require_edit_role(membership)

    pages = (
        (
            await session.execute(
                select(DocumentPage)
                .join(Document, Document.id == DocumentPage.document_id)
                .where(
                    DocumentPage.organization_id == organization_id,
                    DocumentPage.contract_id == contract_id,
                )
                .order_by(DocumentPage.page_number.asc())
            )
        )
        .scalars()
        .all()
    )

    analysis = ContractAnalysis(
        organization_id=organization_id,
        contract_id=contract_id,
        created_by_id=user.id,
        status=AnalysisStatus.PROCESSING,
        prompt_version="v1",
        disclaimer="Análise assistiva, sujeita a revisão profissional.",
    )
    session.add(analysis)
    await session.flush()

    if not pages:
        analysis.status = AnalysisStatus.INCONCLUSIVE
        analysis.disclaimer = (
            "Análise inconclusiva: nenhum texto extraído foi encontrado."
        )
        await session.commit()
        await session.refresh(analysis)
        return analysis

    pseudonymizer = Pseudonymizer(organization_id=str(organization_id))
    contract_text_parts: list[str] = []
    for page in pages:
        pseudonymized = pseudonymizer.pseudonymize(page.text)
        contract_text_parts.append(f"[PÁGINA {page.page_number}]\n{pseudonymized.text}")
    contract_text = "\n\n".join(contract_text_parts)

    reference_rows = (
        await session.execute(
            select(KnowledgeChunk, KnowledgeDocument, KnowledgeVersion)
            .join(
                KnowledgeDocument,
                KnowledgeDocument.id == KnowledgeChunk.knowledge_document_id,
            )
            .join(
                KnowledgeVersion,
                KnowledgeVersion.id == KnowledgeChunk.knowledge_version_id,
            )
            .where(
                KnowledgeDocument.status == "published",
                KnowledgeVersion.status == "published",
                KnowledgeDocument.jurisdiction == "BR",
            )
        )
    ).all()

    from datetime import date

    today = date.today()
    retrieved_references: list[tuple[LegalReference, float]] = []
    for chunk, document, version in reference_rows:
        if version.effective_from > today:
            continue
        if version.effective_to is not None and version.effective_to < today:
            continue
        score = lexical_score(contract_text, chunk.text)
        if score > 0:
            retrieved_references.append(
                (
                    LegalReference(
                        norm_identifier=document.norm_identifier,
                        title=document.title,
                        canonical_url=document.canonical_url,
                    ),
                    score,
                )
            )

    retrieved_references.sort(key=lambda item: item[1], reverse=True)
    references = [item[0] for item in retrieved_references[:10]]

    client = GeminiAnalysisClient(get_settings())
    result = await client.analyze(contract_text, references)

    if not result.findings:
        analysis.status = AnalysisStatus.INCONCLUSIVE
        analysis.disclaimer = result.disclaimer
    else:
        analysis.status = AnalysisStatus.COMPLETED
        analysis.disclaimer = result.disclaimer

    for finding in result.findings:
        matching_page = next(
            (page for page in pages if finding.clause_text[:80] in page.text),
            pages[0],
        )
        clause = ContractClause(
            organization_id=organization_id,
            analysis_id=analysis.id,
            document_page_id=matching_page.id,
            page_number=matching_page.page_number,
            text=finding.clause_text,
        )
        session.add(clause)
        await session.flush()

        risk = ClauseRisk(
            organization_id=organization_id,
            analysis_id=analysis.id,
            clause_id=clause.id,
            category=finding.category,
            description=finding.description,
            risk_level=RiskLevel(finding.risk_level.value),
            status=FindingStatus(finding.status.value),
            confidence=finding.confidence,
            review_required=finding.review_required,
            suggestion=finding.suggestion,
            legal_references_json=json.dumps(
                [reference.model_dump() for reference in finding.references],
                ensure_ascii=False,
            ),
        )
        session.add(risk)

    await session.commit()
    await session.refresh(analysis)
    return analysis


@router.get("/{analysis_id}", response_model=ContractAnalysisRead)
async def get_analysis(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    analysis_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    membership: Annotated[Membership, Depends(require_membership)],
) -> ContractAnalysis:
    analysis = await session.scalar(
        select(ContractAnalysis).where(
            ContractAnalysis.id == analysis_id,
            ContractAnalysis.organization_id == organization_id,
            ContractAnalysis.contract_id == contract_id,
        )
    )
    if analysis is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found",
        )
    return analysis
