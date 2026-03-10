"""Authentication endpoints: register, login, refresh, me."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.domain.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenRefreshRequest,
    TokenResponse,
    UserResponse,
)
from app.domain.services.auth_service import (
    AuthServiceError,
    InvalidCredentialsError,
    InvalidTokenError,
    OrganizationNotFoundError,
    UserAlreadyExistsError,
    login_user,
    refresh_access_token,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
)
async def register(data: RegisterRequest, db: DbSession):
    """Register a new user and optionally create an organization."""
    try:
        tokens, user = await register_user(db, data)
        return {"tokens": tokens.model_dump(), "user": user.model_dump()}
    except UserAlreadyExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except OrganizationNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except AuthServiceError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/login", response_model=dict)
async def login(data: LoginRequest, db: DbSession):
    """Authenticate and return JWT tokens."""
    try:
        tokens, user = await login_user(db, data)
        return {"tokens": tokens.model_dump(), "user": user.model_dump()}
    except InvalidCredentialsError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: TokenRefreshRequest, db: DbSession):
    """Refresh an access token using a valid refresh token."""
    try:
        tokens = await refresh_access_token(db, data.refresh_token)
        return tokens
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)
        )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: CurrentUser, db: DbSession):
    """Get the current authenticated user's profile."""
    from sqlalchemy import select

    from app.domain.models.organization import Organization

    org_result = await db.execute(
        select(Organization).where(Organization.id == current_user.organization_id)
    )
    org = org_result.scalar_one_or_none()

    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        is_active=current_user.is_active,
        organization_id=current_user.organization_id,
        organization_name=org.name if org else None,
    )
