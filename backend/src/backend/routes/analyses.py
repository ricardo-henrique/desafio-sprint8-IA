import json
import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..api.dependencies.tenant import require_membership
from ..core.security import current_active_user
from ..db.session import get_db_session
from ..models.analysis import (
    AnalysisStatus,
    ClauseRisk,
    ContractAnalysis,
    ContractClause,
)
from ..models.contract import Contract, ContractStatus
from ..models.organization import Membership, MembershipRole
from ..models.processing_job import ProcessingJob
from ..models.user import User
from ..schemas.analysis_read import (
    AnalysisFindingRead,
    AnalysisReportRead,
    ContractAnalysisRead,
    LegalReferenceRead,
)
from ..schemas.processing_job import ProcessingJobRead
from ..workers.analysis_worker import run_analysis_job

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
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    membership: Annotated[Membership, Depends(require_membership)],
    user: Annotated[User, Depends(current_active_user)],
) -> ContractAnalysis:
    require_edit_role(membership)

    contract = await session.scalar(
        select(Contract).where(
            Contract.id == contract_id,
            Contract.organization_id == organization_id,
            Contract.status != ContractStatus.DELETED,
        )
    )
    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found",
        )

    analysis = ContractAnalysis(
        organization_id=organization_id,
        contract_id=contract_id,
        created_by_id=user.id,
        status=AnalysisStatus.QUEUED,
        prompt_version="v1",
        disclaimer="Análise assistiva, sujeita a revisão profissional.",
    )
    session.add(analysis)
    await session.flush()

    job = ProcessingJob(
        organization_id=organization_id,
        analysis_id=analysis.id,
        task_name="analyze_contract",
        payload_json=json.dumps(
            {
                "organization_id": str(organization_id),
                "contract_id": str(contract_id),
                "analysis_id": str(analysis.id),
            }
        ),
    )
    session.add(job)
    await session.commit()
    await session.refresh(analysis)

    background_tasks.add_task(run_analysis_job, job.id)
    return analysis


@router.get("/{analysis_id}/jobs", response_model=list[ProcessingJobRead])
async def list_analysis_jobs(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    analysis_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    membership: Annotated[Membership, Depends(require_membership)],
) -> list[ProcessingJob]:
    jobs = (
        (
            await session.execute(
                select(ProcessingJob)
                .where(
                    ProcessingJob.organization_id == organization_id,
                    ProcessingJob.analysis_id == analysis_id,
                )
                .order_by(ProcessingJob.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return list(jobs)


@router.get("/{analysis_id}/report", response_model=AnalysisReportRead)
async def get_analysis_report(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    analysis_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    membership: Annotated[Membership, Depends(require_membership)],
) -> AnalysisReportRead:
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

    rows = (
        await session.execute(
            select(ClauseRisk, ContractClause)
            .join(ContractClause, ContractClause.id == ClauseRisk.clause_id)
            .where(
                ClauseRisk.organization_id == organization_id,
                ClauseRisk.analysis_id == analysis_id,
            )
            .order_by(ContractClause.page_number.asc(), ClauseRisk.category.asc())
        )
    ).all()

    findings: list[AnalysisFindingRead] = []
    for risk, clause in rows:
        try:
            raw_references = json.loads(risk.legal_references_json)
            if not isinstance(raw_references, list):
                raw_references = []
        except (json.JSONDecodeError, TypeError):
            raw_references = []

        references = [
            LegalReferenceRead.model_validate(reference)
            for reference in raw_references
            if isinstance(reference, dict)
        ]
        findings.append(
            AnalysisFindingRead(
                id=risk.id,
                clause_id=clause.id,
                page_number=clause.page_number,
                clause_text=clause.text,
                category=risk.category,
                description=risk.description,
                risk_level=risk.risk_level,
                status=risk.status,
                confidence=risk.confidence,
                review_required=risk.review_required,
                suggestion=risk.suggestion,
                legal_references=references,
            )
        )

    return AnalysisReportRead(
        analysis=ContractAnalysisRead.model_validate(analysis),
        findings=findings,
    )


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
