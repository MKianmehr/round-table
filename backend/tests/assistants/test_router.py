import uuid

import pytest
from httpx import AsyncClient


def _sample_llm_credential(**overrides) -> dict:
    base = {
        "name": "primary",
        "description": "Primary OpenAI credential",
        "provider": "openai",
        "api_key": "sk-test-1234567890",
    }
    base.update(overrides)
    return base


def _sample_assistant(llm_credential_id: str, **overrides) -> dict:
    base = {
        "name": "Research Helper",
        "description": "An assistant for research tasks",
        "icon": "robot",
        "system_prompt": "You are a helpful research assistant.",
        "tools": ["web_search", "calculator"],
        "starter_messages": [
            {"name": "Summarize paper", "message": "Summarize this paper for me"},
            {"name": "Find sources", "message": "Find recent sources on X"},
        ],
        "is_public": False,
        "is_active": True,
        "llm_credential_id": llm_credential_id,
    }
    base.update(overrides)
    return base


async def _create_llm_credential(
    client: AsyncClient, token: str, auth_headers, **overrides
) -> str:
    resp = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_llm_credential(**overrides),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


# ── Create ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_assistant_success(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("create.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)

    resp = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(cred_id),
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["name"] == "Research Helper"
    assert body["description"] == "An assistant for research tasks"
    assert body["icon"] == "robot"
    assert body["system_prompt"] == "You are a helpful research assistant."
    assert body["tools"] == ["web_search", "calculator"]
    assert len(body["starter_messages"]) == 2
    assert body["starter_messages"][0]["name"] == "Summarize paper"
    assert body["is_public"] is False
    assert body["is_active"] is True
    assert body["llm_credential_id"] == cred_id
    assert "id" in body
    assert "user_id" in body
    assert "created_at" in body
    assert "updated_at" in body


@pytest.mark.asyncio
async def test_create_assistant_duplicate_name_same_user(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("dup.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)

    first = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(cred_id),
    )
    assert first.status_code == 201
    second = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(cred_id),
    )
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_create_assistant_same_name_different_users(
    client: AsyncClient, register_and_login, auth_headers
):
    token_a = await register_and_login("ca_a.asst@example.com")
    token_b = await register_and_login("ca_b.asst@example.com")
    cred_a = await _create_llm_credential(client, token_a, auth_headers)
    cred_b = await _create_llm_credential(client, token_b, auth_headers)

    resp_a = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token_a),
        json=_sample_assistant(cred_a),
    )
    resp_b = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token_b),
        json=_sample_assistant(cred_b),
    )
    assert resp_a.status_code == 201
    assert resp_b.status_code == 201


@pytest.mark.asyncio
async def test_create_assistant_invalid_llm_credential_id(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("badllm.asst@example.com")
    random_id = str(uuid.uuid4())
    resp = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(random_id),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_assistant_other_users_llm_credential_id(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("llm_owner.asst@example.com")
    token_attacker = await register_and_login("attacker.asst@example.com")
    cred_id = await _create_llm_credential(client, token_owner, auth_headers)

    resp = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token_attacker),
        json=_sample_assistant(cred_id),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_assistant_missing_required_field(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("missing.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)

    body = _sample_assistant(cred_id)
    del body["system_prompt"]
    resp = await client.post(
        "/api/v1/assistants/", headers=auth_headers(token), json=body
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_create_assistant_invalid_starter_message(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("badstarter.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)

    body = _sample_assistant(
        cred_id,
        starter_messages=[{"name": "only name, no message"}],
    )
    resp = await client.post(
        "/api/v1/assistants/", headers=auth_headers(token), json=body
    )
    assert resp.status_code == 422


# ── List ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_assistants_isolated_per_user(
    client: AsyncClient, register_and_login, auth_headers
):
    token_a = await register_and_login("list_a.asst@example.com")
    token_b = await register_and_login("list_b.asst@example.com")
    cred_a = await _create_llm_credential(client, token_a, auth_headers)
    cred_b = await _create_llm_credential(client, token_b, auth_headers)

    for name in ("alpha", "beta"):
        await client.post(
            "/api/v1/assistants/",
            headers=auth_headers(token_a),
            json=_sample_assistant(cred_a, name=name),
        )
    await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token_b),
        json=_sample_assistant(cred_b, name="gamma"),
    )

    resp_a = await client.get("/api/v1/assistants/", headers=auth_headers(token_a))
    resp_b = await client.get("/api/v1/assistants/", headers=auth_headers(token_b))
    assert resp_a.status_code == 200
    assert resp_b.status_code == 200
    names_a = {a["name"] for a in resp_a.json()}
    names_b = {a["name"] for a in resp_b.json()}
    assert names_a == {"alpha", "beta"}
    assert names_b == {"gamma"}


@pytest.mark.asyncio
async def test_list_assistants_pagination(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("page.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    for name in ("one", "two", "three"):
        await client.post(
            "/api/v1/assistants/",
            headers=auth_headers(token),
            json=_sample_assistant(cred_id, name=name),
        )

    resp = await client.get("/api/v1/assistants/?limit=1", headers=auth_headers(token))
    assert resp.status_code == 200
    assert len(resp.json()) == 1


# ── Get ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_assistant_own(client: AsyncClient, register_and_login, auth_headers):
    token = await register_and_login("getown.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    created = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(cred_id),
    )
    assistant_id = created.json()["id"]

    resp = await client.get(
        f"/api/v1/assistants/{assistant_id}", headers=auth_headers(token)
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == assistant_id


@pytest.mark.asyncio
async def test_get_assistant_not_owned_returns_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("getowner.asst@example.com")
    token_other = await register_and_login("getother.asst@example.com")
    cred_id = await _create_llm_credential(client, token_owner, auth_headers)
    created = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token_owner),
        json=_sample_assistant(cred_id),
    )
    assistant_id = created.json()["id"]

    resp = await client.get(
        f"/api/v1/assistants/{assistant_id}", headers=auth_headers(token_other)
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_assistant_nonexistent(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("nope.asst@example.com")
    resp = await client.get(
        f"/api/v1/assistants/{uuid.uuid4()}", headers=auth_headers(token)
    )
    assert resp.status_code == 404


# ── Update ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_update_assistant_partial(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("upd.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    created = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(cred_id),
    )
    assistant_id = created.json()["id"]

    resp = await client.patch(
        f"/api/v1/assistants/{assistant_id}",
        headers=auth_headers(token),
        json={"description": "Updated description", "is_public": True},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["description"] == "Updated description"
    assert body["is_public"] is True
    # Unchanged fields retained
    assert body["name"] == "Research Helper"
    assert body["system_prompt"] == "You are a helpful research assistant."


@pytest.mark.asyncio
async def test_update_assistant_duplicate_name(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("upddup.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(cred_id, name="first"),
    )
    second = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(cred_id, name="second"),
    )
    second_id = second.json()["id"]

    resp = await client.patch(
        f"/api/v1/assistants/{second_id}",
        headers=auth_headers(token),
        json={"name": "first"},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_update_assistant_llm_credential_to_not_owned(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("updown.asst@example.com")
    token_other = await register_and_login("updother.asst@example.com")
    cred_owner = await _create_llm_credential(client, token_owner, auth_headers)
    cred_other = await _create_llm_credential(client, token_other, auth_headers)
    created = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token_owner),
        json=_sample_assistant(cred_owner),
    )
    assistant_id = created.json()["id"]

    resp = await client.patch(
        f"/api/v1/assistants/{assistant_id}",
        headers=auth_headers(token_owner),
        json={"llm_credential_id": cred_other},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_assistant_not_owned_returns_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("updnoown.asst@example.com")
    token_other = await register_and_login("updnoother.asst@example.com")
    cred_id = await _create_llm_credential(client, token_owner, auth_headers)
    created = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token_owner),
        json=_sample_assistant(cred_id),
    )
    assistant_id = created.json()["id"]

    resp = await client.patch(
        f"/api/v1/assistants/{assistant_id}",
        headers=auth_headers(token_other),
        json={"description": "hijack"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_assistant_empty_body_noop(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("updempty.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    created = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(cred_id),
    )
    assistant_id = created.json()["id"]
    original = created.json()

    resp = await client.patch(
        f"/api/v1/assistants/{assistant_id}",
        headers=auth_headers(token),
        json={},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == original["name"]
    assert resp.json()["description"] == original["description"]


# ── Delete ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_assistant(client: AsyncClient, register_and_login, auth_headers):
    token = await register_and_login("del.asst@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    created = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token),
        json=_sample_assistant(cred_id),
    )
    assistant_id = created.json()["id"]

    resp = await client.delete(
        f"/api/v1/assistants/{assistant_id}", headers=auth_headers(token)
    )
    assert resp.status_code == 204

    resp2 = await client.delete(
        f"/api/v1/assistants/{assistant_id}", headers=auth_headers(token)
    )
    assert resp2.status_code == 404


@pytest.mark.asyncio
async def test_delete_assistant_not_owned_returns_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("delown.asst@example.com")
    token_other = await register_and_login("delother.asst@example.com")
    cred_id = await _create_llm_credential(client, token_owner, auth_headers)
    created = await client.post(
        "/api/v1/assistants/",
        headers=auth_headers(token_owner),
        json=_sample_assistant(cred_id),
    )
    assistant_id = created.json()["id"]

    resp = await client.delete(
        f"/api/v1/assistants/{assistant_id}", headers=auth_headers(token_other)
    )
    assert resp.status_code == 404


# ── Auth ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_endpoints_require_auth(client: AsyncClient):
    dummy_id = str(uuid.uuid4())
    body = _sample_assistant(dummy_id)

    resp = await client.get("/api/v1/assistants/")
    assert resp.status_code in {401, 403}

    resp = await client.post("/api/v1/assistants/", json=body)
    assert resp.status_code in {401, 403}

    resp = await client.get(f"/api/v1/assistants/{dummy_id}")
    assert resp.status_code in {401, 403}

    resp = await client.patch(f"/api/v1/assistants/{dummy_id}", json={"name": "x"})
    assert resp.status_code in {401, 403}

    resp = await client.delete(f"/api/v1/assistants/{dummy_id}")
    assert resp.status_code in {401, 403}
