"""Organization management business logic."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.organization import Organization
from app.domain.models.user import User
from app.domain.schemas.organization import OrganizationUpdate
from app.domain.schemas.user import UserCreate, UserUpdate


async def get_organization(
    db: AsyncSession, org_id: uuid.UUID
) -> Organization | None:
    result = await db.execute(
        select(Organization).where(Organization.id == org_id)
    )
    return result.scalar_one_or_none()


async def update_organization(
    db: AsyncSession, org_id: uuid.UUID, data: OrganizationUpdate
) -> Organization | None:
    org = await get_organization(db, org_id)
    if not org:
        return None
    if data.name is not None:
        org.name = data.name
    if data.description is not None:
        org.description = data.description
    await db.flush()
    return org


async def list_org_users(
    db: AsyncSession, org_id: uuid.UUID
) -> list[User]:
    """List all users in an organization. Strict tenant isolation."""
    result = await db.execute(
        select(User).where(User.organization_id == org_id).order_by(User.created_at)
    )
    return list(result.scalars().all())


async def create_org_user(
    db: AsyncSession, org_id: uuid.UUID, data: UserCreate
) -> User:
    """Create a new user within an organization (admin only)."""
    from app.core.security import hash_password

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=data.role,
        organization_id=org_id,
    )
    db.add(user)
    await db.flush()
    return user


async def update_org_user(
    db: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID, data: UserUpdate
) -> User | None:
    """Update a user within an organization. Strict tenant isolation."""
    result = await db.execute(
        select(User).where(User.id == user_id, User.organization_id == org_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        return None

    if data.full_name is not None:
        user.full_name = data.full_name
    if data.role is not None:
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active
    await db.flush()
    return user
