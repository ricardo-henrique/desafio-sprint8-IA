import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..api.dependencies.tenant import require_membership
from ..core.security import current_active_user
from ..db.session import get_db_session
from ..models.contract import Contract, ContractStatus
from ..models.organization import Membership, MembershipRole
from ..models.user import User
from ..schemas.contract import ContractCreate, ContractRead, ContractUpdate

router = APIRouter(
    prefix="/organizations/{organization_id}/contracts", tags=["contracts"]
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


def require_admin_role(membership: Membership) -> None:
    if membership.role not in {MembershipRole.OWNER, MembershipRole.ADMIN}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient organization permission",
        )


@router.post("", response_model=ContractRead, status_code=status.HTTP_201_CREATED)
async def create_contract(
    organization_id: uuid.UUID,
    payload: ContractCreate,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
    user: User = Depends(current_active_user),
) -> Contract:
    require_edit_role(membership)
    contract = Contract(
        organization_id=organization_id,
        created_by_id=user.id,
        title=payload.title,
        status=ContractStatus.DRAFT,
    )
    session.add(contract)
    await session.commit()
    await session.refresh(contract)
    return contract


@router.get("", response_model=list[ContractRead])
async def list_contracts(
    organization_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> list[Contract]:
    result = await session.execute(
        select(Contract)
        .where(
            Contract.organization_id == organization_id,
            Contract.status != ContractStatus.DELETED,
        )
        .order_by(Contract.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{contract_id}", response_model=ContractRead)
async def get_contract(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> Contract:
    contract = await session.scalar(
        select(Contract).where(
            Contract.id == contract_id,
            Contract.organization_id == organization_id,
            Contract.status != ContractStatus.DELETED,
        )
    )
    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found"
        )
    return contract


@router.patch("/{contract_id}", response_model=ContractRead)
async def update_contract(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    payload: ContractUpdate,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> Contract:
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
            status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found"
        )
    contract.title = payload.title
    await session.commit()
    await session.refresh(contract)
    return contract


@router.delete("/{contract_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contract(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> None:
    require_admin_role(membership)
    contract = await session.scalar(
        select(Contract).where(
            Contract.id == contract_id,
            Contract.organization_id == organization_id,
            Contract.status != ContractStatus.DELETED,
        )
    )
    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found"
        )
    contract.status = ContractStatus.DELETED
    await session.commit()
