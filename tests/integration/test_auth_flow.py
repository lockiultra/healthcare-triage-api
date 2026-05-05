"""End-to-end tests for the auth flow."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login_returns_jwt_pair(client: AsyncClient) -> None:
    payload = {
        "email": "anna@example.com",
        "password": "Str0ng!Pass",
        "full_name": "Анна Иванова",
        "role": "patient",
    }
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["email"] == payload["email"]
    assert body["role"] == "patient"

    r = await client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert r.status_code == 200, r.text
    tokens = r.json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]
    assert tokens["token_type"] == "bearer"
    assert tokens["expires_in"] > 0


@pytest.mark.asyncio
async def test_register_duplicate_email_conflicts(client: AsyncClient) -> None:
    payload = {
        "email": "dup@example.com",
        "password": "Str0ng!Pass",
        "full_name": "Dup",
    }
    assert (await client.post("/api/v1/auth/register", json=payload)).status_code == 201
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_login_with_wrong_password_unauthorized(client: AsyncClient) -> None:
    payload = {
        "email": "bob@example.com",
        "password": "Str0ng!Pass",
        "full_name": "Bob",
    }
    await client.post("/api/v1/auth/register", json=payload)
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": "wrong-password"},
    )
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_me_endpoint_requires_token(client: AsyncClient) -> None:
    r = await client.get("/api/v1/users/me")
    assert r.status_code == 401
