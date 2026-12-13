from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import select
from starlette import status

from core.security import verify_password
from models.user import UserModel

TEST_ADMIN_EMAIL = "admin@example.com"
TEST_ADMIN_PASSWORD = "test-admin-password"


async def _signup(
    client: AsyncClient,
    *,
    email: str = "alice@example.com",
    password: str = "StrongPassword123",
    name: str = "Alice",
) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/auth/signup",
        json={"email": email, "password": password, "name": name},
    )
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


@pytest.mark.anyio
async def test_signup_returns_user_and_token_pair(client: AsyncClient) -> None:
    payload = await _signup(client, email="Alice@Example.com")

    user = payload["user"]
    assert user["email"] == "alice@example.com"
    assert user["name"] == "Alice"
    assert user["role"] == "user"
    assert user["id"]
    assert payload["accessToken"]
    assert payload["refreshToken"]
    assert "access_token" not in payload
    assert "refresh_token" not in payload


@pytest.mark.anyio
async def test_signup_rejects_duplicate_email(client: AsyncClient) -> None:
    await _signup(client)

    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "alice@example.com",
            "password": "AnotherPassword123",
            "name": "Alice",
        },
    )

    assert response.status_code == status.HTTP_409_CONFLICT


@pytest.mark.anyio
async def test_signup_rejects_admin_email(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": TEST_ADMIN_EMAIL,
            "password": "AnotherPassword123",
            "name": "Fake Admin",
        },
    )

    assert response.status_code == status.HTTP_409_CONFLICT


@pytest.mark.anyio
async def test_signup_rejects_invalid_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "short@example.com",
            "password": "short",
            "name": "Short",
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.anyio
async def test_login_returns_tokens(client: AsyncClient) -> None:
    await _signup(client)

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "ALICE@example.com", "password": "StrongPassword123"},
    )

    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["user"]["email"] == "alice@example.com"
    assert payload["accessToken"]
    assert payload["refreshToken"]


@pytest.mark.anyio
async def test_login_rejects_wrong_password(client: AsyncClient) -> None:
    await _signup(client)

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword123"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.anyio
async def test_login_rejects_unknown_email(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "StrongPassword123"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.anyio
async def test_admin_login_returns_admin_role(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": TEST_ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD},
    )

    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["user"]["role"] == "admin"
    assert payload["user"]["id"] == "admin"


@pytest.mark.anyio
async def test_admin_login_uses_environment_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": TEST_ADMIN_EMAIL, "password": "wrong-admin-password"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.anyio
async def test_password_is_stored_as_hash(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    password = "StrongPassword123"
    await _signup(client, password=password)

    async with app.state.database.session_factory() as session:
        user = await session.scalar(select(UserModel).where(UserModel.email == "alice@example.com"))

    assert user is not None
    assert user.password_hash != password
    assert password not in user.password_hash
    assert verify_password(password, user.password_hash)


@pytest.mark.anyio
async def test_middleware_rejects_invalid_access_token(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/sandboxes",
        headers={"Authorization": "Bearer not-a-jwt"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.anyio
async def test_middleware_rejects_refresh_token(client: AsyncClient) -> None:
    tokens = await _signup(client)

    response = await client.post(
        "/api/v1/sandboxes",
        headers={"Authorization": f"Bearer {tokens['refreshToken']}"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
