"""Tests for organization and user management endpoints."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def _register_admin(client: AsyncClient) -> dict:
    """Helper: register an admin and return tokens + user."""
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "admin@test.com",
            "password": "StrongPass123!",
            "full_name": "Admin User",
            "organization_name": "Test Corp",
            "organization_slug": "test-corp",
        },
    )
    return response.json()


async def _register_operator(client: AsyncClient) -> dict:
    """Helper: register an operator in existing org."""
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "operator@test.com",
            "password": "StrongPass123!",
            "full_name": "Operator User",
            "invite_code": "test-corp",
        },
    )
    return response.json()


def _auth_header(data: dict) -> dict:
    return {"Authorization": f"Bearer {data['tokens']['access_token']}"}


async def test_get_current_org(client: AsyncClient):
    """Any authenticated user can view their org."""
    admin_data = await _register_admin(client)
    response = await client.get(
        "/api/organizations/current",
        headers=_auth_header(admin_data),
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Test Corp"
    assert response.json()["slug"] == "test-corp"


async def test_update_org_admin_only(client: AsyncClient):
    """Only admins can update organization details."""
    admin_data = await _register_admin(client)
    operator_data = await _register_operator(client)

    # Admin can update
    response = await client.patch(
        "/api/organizations/current",
        json={"name": "Updated Corp"},
        headers=_auth_header(admin_data),
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Corp"

    # Operator cannot update
    response = await client.patch(
        "/api/organizations/current",
        json={"name": "Hacked Corp"},
        headers=_auth_header(operator_data),
    )
    assert response.status_code == 403


async def test_list_users_supervisor_or_admin(client: AsyncClient):
    """Supervisors and admins can list org users. Operators cannot."""
    admin_data = await _register_admin(client)
    operator_data = await _register_operator(client)

    # Admin can list
    response = await client.get(
        "/api/organizations/current/users",
        headers=_auth_header(admin_data),
    )
    assert response.status_code == 200
    users = response.json()
    assert len(users) == 2

    # Operator cannot list
    response = await client.get(
        "/api/organizations/current/users",
        headers=_auth_header(operator_data),
    )
    assert response.status_code == 403


async def test_create_user_admin_only(client: AsyncClient):
    """Only admins can create users in the org."""
    admin_data = await _register_admin(client)

    response = await client.post(
        "/api/organizations/current/users",
        json={
            "email": "newuser@test.com",
            "password": "Pass123!",
            "full_name": "New User",
            "role": "supervisor",
        },
        headers=_auth_header(admin_data),
    )
    assert response.status_code == 201
    assert response.json()["role"] == "supervisor"


async def test_update_user_admin_only(client: AsyncClient):
    """Admin can update user roles and status."""
    admin_data = await _register_admin(client)
    operator_data = await _register_operator(client)
    operator_id = operator_data["user"]["id"]

    # Admin promotes operator to supervisor
    response = await client.patch(
        f"/api/organizations/current/users/{operator_id}",
        json={"role": "supervisor"},
        headers=_auth_header(admin_data),
    )
    assert response.status_code == 200
    assert response.json()["role"] == "supervisor"


async def test_tenant_isolation(client: AsyncClient):
    """Users from org A cannot see or modify org B data."""
    # Create org A
    admin_a = await client.post(
        "/api/auth/register",
        json={
            "email": "admin@a.com",
            "password": "Pass123!",
            "full_name": "Admin A",
            "organization_name": "Org A",
            "organization_slug": "org-a",
        },
    )

    # Create org B
    admin_b = await client.post(
        "/api/auth/register",
        json={
            "email": "admin@b.com",
            "password": "Pass123!",
            "full_name": "Admin B",
            "organization_name": "Org B",
            "organization_slug": "org-b",
        },
    )

    # Admin A lists users - should only see org A users
    response = await client.get(
        "/api/organizations/current/users",
        headers=_auth_header(admin_a.json()),
    )
    assert response.status_code == 200
    users = response.json()
    assert len(users) == 1
    assert users[0]["email"] == "admin@a.com"

    # Admin B lists users - should only see org B users
    response = await client.get(
        "/api/organizations/current/users",
        headers=_auth_header(admin_b.json()),
    )
    assert response.status_code == 200
    users = response.json()
    assert len(users) == 1
    assert users[0]["email"] == "admin@b.com"
