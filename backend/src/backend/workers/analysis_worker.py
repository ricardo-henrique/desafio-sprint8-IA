import json
import uuid
from datetime import date

from sqlalchemy import select

from ..core.config import get_settings
from ..db.session import session_maker
from ..integrations.gemini import GeminiAnalysisClient
from ..models.analysis import (
    AnalysisStatus,
    ClauseRisk,
    ContractAnalysis,
    ContractClause,
    FindingStatus,
    RiskLevel,
)
from ..models.document import Document, DocumentStatus
from ..models.document_page import DocumentPage
from ..models.legal_knowledge import KnowledgeChunk, KnowledgeDocument, KnowledgeVersion
from ..models.processing_job import JobStatus, ProcessingJob
from ..modules.anonymization import Pseudonymizer
from ..modules.rag.retrieval import lexical_score
from ..schemas.analysis import LegalReference


async def run_analysis_job(job_id: uuid.UUID) -> None:
    async with session_maker() as session:
        job = await session.get(ProcessingJob, job_id)
        if job is None or job.status == JobStatus.CANCELLED:
            return

        job.status = JobStatus.RUNNING
        job.attempts += 1
        await session.commit()

        try:
            payload = json.loads(job.payload_json)
            organization_id = uuid.UUID(payload["organization_id"])
            contract_id = uuid.UUID(payload["contract_id"])
            analysis_id = uuid.UUID(payload["analysis_id"])

            analysis = await session.get(ContractAnalysis, analysis_id)
            if analysis is None:
                raise RuntimeError("Analysis not found")

            pages = (
                (
                    await session.execute(
                        select(DocumentPage)
                        .join(Document, Document.id == DocumentPage.document_id)
                        .where(
                            DocumentPage.organization_id == organization_id,
                            DocumentPage.contract_id == contract_id,
                            Document.status != DocumentStatus.DELETED,
                        )
                        .order_by(DocumentPage.page_number.asc())
                    )
                )
                .scalars()
                .all()
            )

            if not pages:
                analysis.status = AnalysisStatus.INCONCLUSIVE
                analysis.disclaimer = (
                    "Análise inconclusiva: nenhum texto extraído foi encontrado."
                )
                job.status = JobStatus.COMPLETED
                await session.commit()
                return

            pseudonymizer = Pseudonymizer(organization_id=str(organization_id))
            contract_text_parts = [
                f"[PÁGINA {page.page_number}]\n{pseudonymizer.pseudonymize(page.text).text}"
                for page in pages
            ]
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

            today = date.today()
            retrieved: list[tuple[LegalReference, float]] = []
            for chunk, document, version in reference_rows:
                if version.effective_from > today:
                    continue
                if version.effective_to is not None and version.effective_to < today:
                    continue
                score = lexical_score(contract_text, chunk.text)
                if score > 0:
                    retrieved.append(
                        (
                            LegalReference(
                                norm_identifier=document.norm_identifier,
                                title=document.title,
                                canonical_url=document.canonical_url,
                            ),
                            score,
                        )
                    )

            retrieved.sort(key=lambda item: item[1], reverse=True)
            references = [item[0] for item in retrieved[:10]]

            result = await GeminiAnalysisClient(get_settings()).analyze(
                contract_text, references
            )
            analysis.status = (
                AnalysisStatus.COMPLETED
                if result.findings
                else AnalysisStatus.INCONCLUSIVE
            )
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
                session.add(
                    ClauseRisk(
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
                            [
                                reference.model_dump()
                                for reference in finding.references
                            ],
                            ensure_ascii=False,
                        ),
                    )
                )

            job.status = JobStatus.COMPLETED
            await session.commit()
        except Exception as exc:
            await session.rollback()
            job = await session.get(ProcessingJob, job_id)
            if job is not None:
                job.last_error = str(exc)[:4000]
                job.status = (
                    JobStatus.RETRY
                    if job.attempts < job.max_attempts
                    else JobStatus.FAILED
                )
                await session.commit()
