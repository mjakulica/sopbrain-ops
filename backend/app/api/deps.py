"""FastAPI dependencies for authentication and RBAC."""

import uuid
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.models.user import User, UserRole
from app.domain.services.auth_service import InvalidTokenError, get_current_user

security_scheme = HTTPBearer()


async def get_authenticated_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Extract and validate the current user from the Bearer token."""
    try:
        user = await get_current_user(db, credentials.credentials)
        return user
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


# Typed dependency aliases
CurrentUser = Annotated[User, Depends(get_authenticated_user)]
DbSession = Annotated[AsyncSession, Depends(get_db)]


def require_role(*allowed_roles: UserRole):
    """Dependency factory that enforces role-based access."""

    async def _check_role(current_user: CurrentUser) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Role '{current_user.role.value}'"
                    " is not authorized for this action"
                ),
            )
        return current_user

    return _check_role


# Convenience role dependencies
AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
SupervisorOrAdmin = Annotated[
    User, Depends(require_role(UserRole.ADMIN, UserRole.SUPERVISOR))
]


def get_org_id(current_user: CurrentUser) -> uuid.UUID:
    """Extract org_id from authenticated user for tenant-scoped queries."""
    return current_user.organization_id


OrgId = Annotated[uuid.UUID, Depends(get_org_id)]
