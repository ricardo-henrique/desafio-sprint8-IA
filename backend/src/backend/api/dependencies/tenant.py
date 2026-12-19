import uuid

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.security import current_active_user
from ...db.session import get_db_session
from ...models.organization import Membership
from ...models.user import User


async def require_membership(
    organization_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(current_active_user),
) -> Membership:
    membership = await session.scalar(
        select(Membership).where(
            Membership.organization_id == organization_id,
            Membership.user_id == user.id,
        )
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found"
        )
    return membership
