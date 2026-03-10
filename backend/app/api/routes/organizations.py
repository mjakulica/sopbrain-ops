"""Organization and user management endpoints (admin-scoped)."""

import uuid

from fastapi import APIRouter, HTTPException, status

from app.api.deps import AdminUser, CurrentUser, DbSession, OrgId, SupervisorOrAdmin
from app.domain.schemas.organization import OrganizationResponse, OrganizationUpdate
from app.domain.schemas.user import UserCreate, UserListResponse, UserUpdate
from app.domain.services.org_service import (
    create_org_user,
    get_organization,
    list_org_users,
    update_org_user,
    update_organization,
)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get("/current", response_model=OrganizationResponse)
async def get_current_organization(
    current_user: CurrentUser,
    db: DbSession,
    org_id: OrgId,
):
    """Get the current user's organization."""
    org = await get_organization(db, org_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found"
        )
    return org


@router.patch("/current", response_model=OrganizationResponse)
async def update_current_organization(
    data: OrganizationUpdate,
    admin_user: AdminUser,
    db: DbSession,
    org_id: OrgId,
):
    """Update the current organization (admin only)."""
    org = await update_organization(db, org_id, data)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found"
        )
    return org


@router.get("/current/users", response_model=list[UserListResponse])
async def list_users(
    supervisor_or_admin: SupervisorOrAdmin,
    db: DbSession,
    org_id: OrgId,
):
    """List all users in the current organization (supervisor+ only)."""
    users = await list_org_users(db, org_id)
    return users


@router.post(
    "/current/users",
    response_model=UserListResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    data: UserCreate,
    admin_user: AdminUser,
    db: DbSession,
    org_id: OrgId,
):
    """Create a new user in the current organization (admin only)."""
    user = await create_org_user(db, org_id, data)
    return user


@router.patch("/current/users/{user_id}", response_model=UserListResponse)
async def update_user(
    user_id: uuid.UUID,
    data: UserUpdate,
    admin_user: AdminUser,
    db: DbSession,
    org_id: OrgId,
):
    """Update a user in the current organization (admin only)."""
    user = await update_org_user(db, org_id, user_id, data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return user
