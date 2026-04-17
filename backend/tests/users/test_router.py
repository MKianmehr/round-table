import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_me(client: AsyncClient, register_and_login, auth_headers):
    token = await register_and_login("me@example.com")
    response = await client.get("/api/v1/users/me", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


@pytest.mark.asyncio
async def test_update_me(client: AsyncClient, register_and_login, auth_headers):
    token = await register_and_login("update_me@example.com")
    response = await client.patch(
        "/api/v1/users/me",
        headers=auth_headers(token),
        json={"full_name": "Updated Name"},
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Name"


@pytest.mark.asyncio
async def test_get_me_unauthenticated(client: AsyncClient):
    response = await client.get("/api/v1/users/me")
    assert response.status_code in {401, 403}
