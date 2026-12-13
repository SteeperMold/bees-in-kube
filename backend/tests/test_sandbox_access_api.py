from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from starlette import status

from domain.user import User, UserRole
from services.exceptions import SandboxAccessDeniedError
from services.sandbox_service import Sandbox

TEST_ADMIN_EMAIL = "admin@example.com"
TEST_ADMIN_PASSWORD = "test-admin-password"


class FakeSandboxService:
    def __init__(self) -> None:
        self.created_for: list[User | None] = []
        self.deleted: list[tuple[str, User]] = []
        self.delete_error: Exception | None = None

    async def create_sandbox(self, owner: User | None = None) -> Sandbox:
        self.created_for.append(owner)
        return Sandbox(
            id="sb-test1234",
            status="ready",
            namespace="sandbox-test1234",
            endpoint="https://localhost:8443/k8s/clusters/local",
            kubeconfig="apiVersion: v1\nkind: Config\n",
            created_at=datetime.now(UTC),
        )

    async def delete_sandbox(self, sandbox_id: str, actor: User) -> None:
        if self.delete_error is not None:
            raise self.delete_error
        self.deleted.append((sandbox_id, actor))


async def _signup(client: AsyncClient) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "alice@example.com",
            "password": "StrongPassword123",
            "name": "Alice",
        },
    )
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


async def _login_admin(client: AsyncClient) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": TEST_ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD},
    )
    assert response.status_code == status.HTTP_200_OK
    return response.json()


@pytest.mark.anyio
async def test_anonymous_user_can_create_sandbox(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeSandboxService()
    app.state.sandbox_service = fake

    response = await client.post("/api/v1/sandboxes")

    assert response.status_code == status.HTTP_201_CREATED
    assert fake.created_for == [None]


@pytest.mark.anyio
async def test_authenticated_user_creates_owned_sandbox(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeSandboxService()
    app.state.sandbox_service = fake
    payload = await _signup(client)

    response = await client.post(
        "/api/v1/sandboxes",
        headers={"Authorization": f"Bearer {payload['accessToken']}"},
    )

    assert response.status_code == status.HTTP_201_CREATED
    owner = fake.created_for[0]
    assert owner is not None
    assert owner.id == payload["user"]["id"]
    assert owner.role is UserRole.USER


@pytest.mark.anyio
async def test_anonymous_user_cannot_delete_sandbox(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeSandboxService()
    app.state.sandbox_service = fake

    response = await client.delete("/api/v1/sandboxes/sb-test1234")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert fake.deleted == []


@pytest.mark.anyio
async def test_user_can_delete_own_sandbox(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeSandboxService()
    app.state.sandbox_service = fake
    payload = await _signup(client)

    response = await client.delete(
        "/api/v1/sandboxes/sb-test1234",
        headers={"Authorization": f"Bearer {payload['accessToken']}"},
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert len(fake.deleted) == 1
    assert fake.deleted[0][0] == "sb-test1234"
    assert fake.deleted[0][1].id == payload["user"]["id"]


@pytest.mark.anyio
async def test_user_cannot_delete_foreign_sandbox(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeSandboxService()
    fake.delete_error = SandboxAccessDeniedError("sb-test1234")
    app.state.sandbox_service = fake
    payload = await _signup(client)

    response = await client.delete(
        "/api/v1/sandboxes/sb-test1234",
        headers={"Authorization": f"Bearer {payload['accessToken']}"},
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_admin_can_delete_any_sandbox(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeSandboxService()
    app.state.sandbox_service = fake
    payload = await _login_admin(client)

    response = await client.delete(
        "/api/v1/sandboxes/sb-test1234",
        headers={"Authorization": f"Bearer {payload['accessToken']}"},
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert fake.deleted[0][1].role is UserRole.ADMIN
