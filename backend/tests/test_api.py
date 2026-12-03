import pytest
from httpx import ASGITransport, AsyncClient
from starlette import status

from main import create_app


@pytest.mark.anyio
async def test_test_endpoint_returns_message() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=create_app()),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/test", params={"name": "Alice"})

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "message": "Hello, Alice!",
        "environment": "development",
    }


@pytest.mark.anyio
async def test_test_endpoint_rejects_empty_name() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=create_app()),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/test", params={"name": ""})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
