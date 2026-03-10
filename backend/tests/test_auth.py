"""Tests for authentication endpoints."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_health_check(client: AsyncClient):
    response = await client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


async def test_register_creates_org_and_admin(client: AsyncClient):
    """Registering with org_name creates a new org and assigns admin role."""
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "admin@test.com",
            "password": "StrongPass123!",
            "full_name": "Test Admin",
            "organization_name": "Test Corp",
            "organization_slug": "test-corp",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "tokens" in data
    assert "user" in data
    assert data["tokens"]["access_token"]
    assert data["tokens"]["refresh_token"]
    assert data["user"]["email"] == "admin@test.com"
    assert data["user"]["role"] == "admin"
    assert data["user"]["organization_name"] == "Test Corp"


async def test_register_duplicate_org_slug(client: AsyncClient):
    """Cannot register two orgs with the same slug."""
    payload = {
        "email": "admin@test.com",
        "password": "StrongPass123!",
        "full_name": "Test Admin",
        "organization_name": "Test Corp",
        "organization_slug": "test-corp",
    }
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 201

    payload["email"] = "admin2@test.com"
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 409


async def test_register_join_existing_org(client: AsyncClient):
    """Register with invite_code joins existing org as operator."""
    # First create an org
    await client.post(
        "/api/auth/register",
        json={
            "email": "admin@test.com",
            "password": "StrongPass123!",
            "full_name": "Admin",
            "organization_name": "Test Corp",
            "organization_slug": "test-corp",
        },
    )

    # Join with invite code (slug)
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "operator@test.com",
            "password": "StrongPass123!",
            "full_name": "Operator",
            "invite_code": "test-corp",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["user"]["role"] == "operator"


async def test_register_no_org_or_invite(client: AsyncClient):
    """Registration without org name or invite code fails."""
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "user@test.com",
            "password": "StrongPass123!",
            "full_name": "User",
        },
    )
    assert response.status_code == 400


async def test_login_success(client: AsyncClient):
    """Login with correct credentials returns tokens."""
    await client.post(
        "/api/auth/register",
        json={
            "email": "admin@test.com",
            "password": "StrongPass123!",
            "full_name": "Admin",
            "organization_name": "Test Corp",
            "organization_slug": "test-corp",
        },
    )

    response = await client.post(
        "/api/auth/login",
        json={"email": "admin@test.com", "password": "StrongPass123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["tokens"]["access_token"]
    assert data["user"]["email"] == "admin@test.com"


async def test_login_wrong_password(client: AsyncClient):
    """Login with wrong password returns 401."""
    await client.post(
        "/api/auth/register",
        json={
            "email": "admin@test.com",
            "password": "StrongPass123!",
            "full_name": "Admin",
            "organization_name": "Test Corp",
            "organization_slug": "test-corp",
        },
    )

    response = await client.post(
        "/api/auth/login",
        json={"email": "admin@test.com", "password": "WrongPass"},
    )
    assert response.status_code == 401


async def test_login_nonexistent_user(client: AsyncClient):
    """Login with nonexistent email returns 401."""
    response = await client.post(
        "/api/auth/login",
        json={"email": "nobody@test.com", "password": "pass"},
    )
    assert response.status_code == 401


async def test_get_me_authenticated(client: AsyncClient):
    """GET /auth/me returns current user info."""
    reg = await client.post(
        "/api/auth/register",
        json={
            "email": "admin@test.com",
            "password": "StrongPass123!",
            "full_name": "Admin",
            "organization_name": "Test Corp",
            "organization_slug": "test-corp",
        },
    )
    token = reg.json()["tokens"]["access_token"]

    response = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "admin@test.com"
    assert data["organization_name"] == "Test Corp"


async def test_get_me_no_token(client: AsyncClient):
    """GET /auth/me without token returns 401 or 403."""
    response = await client.get("/api/auth/me")
    assert response.status_code in (401, 403)


async def test_get_me_invalid_token(client: AsyncClient):
    """GET /auth/me with invalid token returns 401."""
    response = await client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401


async def test_refresh_token(client: AsyncClient):
    """Refresh token endpoint returns new tokens."""
    reg = await client.post(
        "/api/auth/register",
        json={
            "email": "admin@test.com",
            "password": "StrongPass123!",
            "full_name": "Admin",
            "organization_name": "Test Corp",
            "organization_slug": "test-corp",
        },
    )
    refresh_token = reg.json()["tokens"]["refresh_token"]

    response = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["refresh_token"]


async def test_refresh_token_invalid(client: AsyncClient):
    """Invalid refresh token returns 401."""
    response = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": "bad-token"},
    )
    assert response.status_code == 401
