"""Auth-related Pydantic schemas."""

import uuid

from pydantic import BaseModel, EmailStr

from app.domain.models.user import UserRole


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    organization_name: str | None = None  # If provided, creates new org
    organization_slug: str | None = None
    invite_code: str | None = None  # For joining existing org
    role: UserRole = UserRole.OPERATOR


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    organization_id: uuid.UUID
    organization_name: str | None = None

    model_config = {"from_attributes": True}
