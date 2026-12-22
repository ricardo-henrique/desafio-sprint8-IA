import json
import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..api.dependencies.tenant import require_membership
from ..core.security import current_active_user
from ..db.session import get_db_session
from ..models.analysis import AnalysisStatus, ContractAnalysis
from ..models.organization import Membership, MembershipRole
from ..models.processing_job import ProcessingJob
from ..models.user import User
from ..schemas.analysis_read import ContractAnalysisRead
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
