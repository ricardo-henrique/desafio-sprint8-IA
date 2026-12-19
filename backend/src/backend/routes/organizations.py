import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..api.dependencies.tenant import require_membership
from ..core.security import current_active_user
from ..db.session import get_db_session
from ..models.organization import Membership, MembershipRole, Organization
from ..models.user import User
from ..schemas.organization import OrganizationCreate, OrganizationRead

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreate,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(current_active_user),
) -> Organization:
    organization = Organization(name=payload.name, slug=payload.slug)
    session.add(organization)
    await session.flush()

    membership = Membership(
        organization_id=organization.id,
        user_id=user.id,
        role=MembershipRole.OWNER,
    )
    session.add(membership)

    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Organization slug already exists",
        ) from exc

    await session.refresh(organization)
    return organization


@router.get("", response_model=list[OrganizationRead])
async def list_organizations(
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(current_active_user),
) -> list[Organization]:
    result = await session.execute(
        select(Organization)
        .join(Membership, Membership.organization_id == Organization.id)
        .where(Membership.user_id == user.id)
        .order_by(Organization.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{organization_id}", response_model=OrganizationRead)
async def get_organization(
    organization_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> Organization:
    organization = await session.get(Organization, organization_id)
    if organization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found"
        )
    return organization
