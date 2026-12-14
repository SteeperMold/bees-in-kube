from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from starlette import status

from domain.user import User, UserRole
from services.exceptions import SandboxAccessDeniedError
from services.sandbox_service import Sandbox, SandboxError

TEST_ADMIN_EMAIL = "admin@example.com"
TEST_ADMIN_PASSWORD = "test-admin-password"


class FakeSandboxService:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.deleted: list[tuple[str, User]] = []
        self.create_error: Exception | None = None
        self.delete_error: Exception | None = None

    async def create_sandbox(
        self,
        *,
        name: str,
        actor: User | None = None,
        owner_name: str | None = None,
        description: str | None = None,
    ) -> Sandbox:
        if self.create_error is not None:
            raise self.create_error

        self.created.append(
            {
                "name": name,
                "actor": actor,
                "owner_name": owner_name,
                "description": description,
            }
        )

        if actor is not None and actor.role is UserRole.USER:
            resolved_owner = actor.name
        else:
            resolved_owner = owner_name or "anonymous"

        return Sandbox(
            id="sb-test1234",
            name=name,
            owner=resolved_owner,
            description=description,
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

    response = await client.post(
        "/api/v1/sandboxes",
        json={
            "name": "guest-sandbox",
            "owner": "Гость",
            "description": "Песочница без регистрации",
        },
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert fake.created == [
        {
            "name": "guest-sandbox",
            "actor": None,
            "owner_name": "Гость",
            "description": "Песочница без регистрации",
        }
    ]
    body = response.json()
    assert body["name"] == "guest-sandbox"
    assert body["owner"] == "Гость"
    assert body["description"] == "Песочница без регистрации"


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
        json={"name": "user-sandbox"},
        headers={"Authorization": f"Bearer {payload['accessToken']}"},
    )

    assert response.status_code == status.HTTP_201_CREATED
    owner = fake.created[0]["actor"]
    assert owner is not None
    assert owner.id == payload["user"]["id"]
    assert owner.role is UserRole.USER
    assert response.json()["owner"] == owner.name


@pytest.mark.anyio
async def test_create_sandbox_requires_name(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeSandboxService()
    app.state.sandbox_service = fake

    response = await client.post(
        "/api/v1/sandboxes",
        json={"owner": "Гость"},
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert fake.created == []


@pytest.mark.anyio
async def test_create_sandbox_rejects_blank_name(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeSandboxService()
    app.state.sandbox_service = fake

    response = await client.post(
        "/api/v1/sandboxes",
        json={"name": "   ", "owner": "Гость"},
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert fake.created == []


@pytest.mark.anyio
async def test_create_sandbox_maps_service_validation_error(
    client: AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeSandboxService()
    fake.create_error = SandboxError(
        "Укажите имя владельца песочницы",
        HTTPStatus.UNPROCESSABLE_ENTITY,
    )
    app.state.sandbox_service = fake

    response = await client.post(
        "/api/v1/sandboxes",
        json={"name": "guest-sandbox"},
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["detail"] == "Укажите имя владельца песочницы"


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
