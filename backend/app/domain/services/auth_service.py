"""Authentication business logic."""

import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.domain.models.organization import Organization
from app.domain.models.user import User, UserRole
from app.domain.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)


class AuthServiceError(Exception):
    """Base error for auth service."""


class InvalidCredentialsError(AuthServiceError):
    pass


class UserAlreadyExistsError(AuthServiceError):
    pass


class OrganizationNotFoundError(AuthServiceError):
    pass


class InvalidTokenError(AuthServiceError):
    pass


def _slugify(name: str) -> str:
    """Convert org name to URL-safe slug."""
    slug = name.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[-\s]+", "-", slug)
    return slug


async def register_user(
    db: AsyncSession, data: RegisterRequest
) -> tuple[TokenResponse, UserResponse]:
    """Register a new user. Creates an organization if org name is provided."""

    # Determine organization
    org: Organization | None = None

    if data.organization_name:
        # Create new organization - user becomes admin
        slug = data.organization_slug or _slugify(data.organization_name)
        existing_org = await db.execute(
            select(Organization).where(Organization.slug == slug)
        )
        if existing_org.scalar_one_or_none():
            raise UserAlreadyExistsError(
                f"Organization with slug '{slug}' already exists"
            )

        org = Organization(name=data.organization_name, slug=slug)
        db.add(org)
        await db.flush()
        role = UserRole.ADMIN
    elif data.invite_code:
        # Join existing org via invite code (slug-based for MVP)
        result = await db.execute(
            select(Organization).where(Organization.slug == data.invite_code)
        )
        org = result.scalar_one_or_none()
        if not org:
            raise OrganizationNotFoundError(
                f"No organization found for invite code '{data.invite_code}'"
            )
        role = data.role
    else:
        raise AuthServiceError(
            "Must provide either organization_name (to create) or invite_code (to join)"
        )

    # Check if user already exists in this org
    existing_user = await db.execute(
        select(User).where(User.email == data.email, User.organization_id == org.id)
    )
    if existing_user.scalar_one_or_none():
        raise UserAlreadyExistsError(
            f"User with email '{data.email}' already exists in this organization"
        )

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=role,
        organization_id=org.id,
    )
    db.add(user)
    await db.flush()

    tokens = _create_tokens(user)
    user_response = UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        organization_id=user.organization_id,
        organization_name=org.name,
    )

    return tokens, user_response


async def login_user(
    db: AsyncSession, data: LoginRequest
) -> tuple[TokenResponse, UserResponse]:
    """Authenticate a user and return tokens."""
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise InvalidCredentialsError("Invalid email or password")

    if not user.is_active:
        raise InvalidCredentialsError("Account is deactivated")

    # Fetch org name
    org_result = await db.execute(
        select(Organization).where(Organization.id == user.organization_id)
    )
    org = org_result.scalar_one_or_none()

    tokens = _create_tokens(user)
    user_response = UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        organization_id=user.organization_id,
        organization_name=org.name if org else None,
    )

    return tokens, user_response


async def refresh_access_token(db: AsyncSession, refresh_token: str) -> TokenResponse:
    """Issue new access token from a valid refresh token."""
    try:
        payload = decode_token(refresh_token)
    except Exception:
        raise InvalidTokenError("Invalid or expired refresh token")

    if payload.get("type") != "refresh":
        raise InvalidTokenError("Token is not a refresh token")

    user_id = payload.get("sub")
    if not user_id:
        raise InvalidTokenError("Invalid token payload")

    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise InvalidTokenError("User not found or deactivated")

    return _create_tokens(user)


async def get_current_user(db: AsyncSession, token: str) -> User:
    """Resolve the current user from a JWT access token."""
    try:
        payload = decode_token(token)
    except Exception:
        raise InvalidTokenError("Invalid or expired token")

    if payload.get("type") != "access":
        raise InvalidTokenError("Token is not an access token")

    user_id = payload.get("sub")
    if not user_id:
        raise InvalidTokenError("Invalid token payload")

    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise InvalidTokenError("User not found or deactivated")

    return user


def _create_tokens(user: User) -> TokenResponse:
    token_data = {
        "sub": str(user.id),
        "org_id": str(user.organization_id),
        "role": user.role.value,
    }
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )
