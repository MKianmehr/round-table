import pytest
from httpx import AsyncClient


def _sample_credential(**overrides) -> dict:
    base = {
        "name": "primary",
        "description": "Primary OpenAI credential",
        "provider": "openai",
        "api_key": "sk-test-1234567890",
    }
    base.update(overrides)
    return base


# ── Create ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_credential_success(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("create@example.com")
    resp = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_credential(),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "primary"
    assert body["provider"] == "openai"
    assert body["description"] == "Primary OpenAI credential"
    assert "id" in body
    assert "user_id" in body
    # api_key must never be returned
    assert "api_key" not in body


@pytest.mark.asyncio
async def test_create_credential_duplicate_name_same_user(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("dup@example.com")
    first = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_credential(),
    )
    assert first.status_code == 201
    second = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_credential(),
    )
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_create_credential_same_name_different_users(
    client: AsyncClient, register_and_login, auth_headers
):
    token_a = await register_and_login("user_a@example.com")
    token_b = await register_and_login("user_b@example.com")
    resp_a = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token_a),
        json=_sample_credential(),
    )
    resp_b = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token_b),
        json=_sample_credential(),
    )
    assert resp_a.status_code == 201
    assert resp_b.status_code == 201


@pytest.mark.asyncio
async def test_create_credential_invalid_provider(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("badprov@example.com")
    resp = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_credential(provider="cohere"),
    )
    assert resp.status_code == 422


# ── List ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_credentials_isolated_per_user(
    client: AsyncClient, register_and_login, auth_headers
):
    token_a = await register_and_login("list_a@example.com")
    token_b = await register_and_login("list_b@example.com")
    await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token_a),
        json=_sample_credential(name="a1"),
    )
    await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token_a),
        json=_sample_credential(name="a2"),
    )
    await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token_b),
        json=_sample_credential(name="b1"),
    )
    resp_a = await client.get(
        "/api/v1/llm-credentials/", headers=auth_headers(token_a)
    )
    resp_b = await client.get(
        "/api/v1/llm-credentials/", headers=auth_headers(token_b)
    )
    assert resp_a.status_code == 200
    assert resp_b.status_code == 200
    names_a = {c["name"] for c in resp_a.json()}
    names_b = {c["name"] for c in resp_b.json()}
    assert names_a == {"a1", "a2"}
    assert names_b == {"b1"}


# ── Get one ──────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_credential_not_owned_returns_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("owner@example.com")
    token_other = await register_and_login("other@example.com")
    created = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token_owner),
        json=_sample_credential(),
    )
    credential_id = created.json()["id"]
    resp = await client.get(
        f"/api/v1/llm-credentials/{credential_id}", headers=auth_headers(token_other)
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_credential_own(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("getown@example.com")
    created = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_credential(),
    )
    credential_id = created.json()["id"]
    resp = await client.get(
        f"/api/v1/llm-credentials/{credential_id}", headers=auth_headers(token)
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == credential_id
    assert "api_key" not in resp.json()


# ── Update ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_update_credential_partial(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("update@example.com")
    created = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_credential(),
    )
    credential_id = created.json()["id"]
    resp = await client.patch(
        f"/api/v1/llm-credentials/{credential_id}",
        headers=auth_headers(token),
        json={"description": "Updated description"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["description"] == "Updated description"
    # unchanged fields retained
    assert body["name"] == "primary"
    assert body["provider"] == "openai"


@pytest.mark.asyncio
async def test_update_credential_api_key_rotation(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("rotate@example.com")
    created = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_credential(),
    )
    credential_id = created.json()["id"]
    resp = await client.patch(
        f"/api/v1/llm-credentials/{credential_id}",
        headers=auth_headers(token),
        json={"api_key": "sk-rotated-abcdefghij"},
    )
    assert resp.status_code == 200
    # api_key never in response
    assert "api_key" not in resp.json()


@pytest.mark.asyncio
async def test_update_credential_not_owned_returns_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("upd_owner@example.com")
    token_other = await register_and_login("upd_other@example.com")
    created = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token_owner),
        json=_sample_credential(),
    )
    credential_id = created.json()["id"]
    resp = await client.patch(
        f"/api/v1/llm-credentials/{credential_id}",
        headers=auth_headers(token_other),
        json={"description": "hijack"},
    )
    assert resp.status_code == 404


# ── Delete ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_credential(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("delete@example.com")
    created = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_credential(),
    )
    credential_id = created.json()["id"]
    resp = await client.delete(
        f"/api/v1/llm-credentials/{credential_id}", headers=auth_headers(token)
    )
    assert resp.status_code == 204
    # Second delete → 404
    resp2 = await client.delete(
        f"/api/v1/llm-credentials/{credential_id}", headers=auth_headers(token)
    )
    assert resp2.status_code == 404


@pytest.mark.asyncio
async def test_delete_credential_not_owned_returns_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("del_owner@example.com")
    token_other = await register_and_login("del_other@example.com")
    created = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token_owner),
        json=_sample_credential(),
    )
    credential_id = created.json()["id"]
    resp = await client.delete(
        f"/api/v1/llm-credentials/{credential_id}", headers=auth_headers(token_other)
    )
    assert resp.status_code == 404


# ── Auth ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_endpoints_require_auth(client: AsyncClient):
    resp = await client.get("/api/v1/llm-credentials/")
    assert resp.status_code in {401, 403}
    resp = await client.post("/api/v1/llm-credentials/", json=_sample_credential())
    assert resp.status_code in {401, 403}
