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


def _sample_agent(llm_credential_id: str, **overrides) -> dict:
    base = {
        "name": "Research Helper",
        "description": "An agent for research tasks",
        "icon": "robot",
        "system_prompt": "You are a helpful research assistant.",
        "model_name": "gpt-4o-mini",
        "model_settings": {"temperature": 0.7},
        "tools": [],
        "starter_messages": [],
        "is_public": False,
        "is_active": True,
        "llm_credential_id": llm_credential_id,
    }
    base.update(overrides)
    return base


async def _create_llm_credential(client: AsyncClient, token: str, auth_headers) -> str:
    resp = await client.post(
        "/api/v1/llm-credentials/",
        headers=auth_headers(token),
        json=_sample_llm_credential(),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _create_agent(
    client: AsyncClient, token: str, auth_headers, cred_id: str, **overrides
) -> str:
    resp = await client.post(
        "/api/v1/agents/",
        headers=auth_headers(token),
        json=_sample_agent(cred_id, **overrides),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _create_thread(
    client: AsyncClient,
    token: str,
    auth_headers,
    *,
    title: str = "My thread",
    agent_ids: list[str] | None = None,
) -> str:
    body: dict = {"title": title}
    if agent_ids is not None:
        body["agent_ids"] = agent_ids
    resp = await client.post(
        "/api/v1/chat/threads",
        headers=auth_headers(token),
        json=body,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


# ── Create thread with agent_ids ─────────────────────────────


@pytest.mark.asyncio
async def test_create_thread_with_agent_ids_populates_roster(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.create.with@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    a1 = await _create_agent(client, token, auth_headers, cred_id, name="Alpha")
    a2 = await _create_agent(client, token, auth_headers, cred_id, name="Beta")

    thread_id = await _create_thread(client, token, auth_headers, agent_ids=[a1, a2])

    detail = await client.get(
        f"/api/v1/chat/threads/{thread_id}", headers=auth_headers(token)
    )
    assert detail.status_code == 200
    roster_ids = {a["id"] for a in detail.json()["agents"]}
    assert roster_ids == {a1, a2}


@pytest.mark.asyncio
async def test_create_thread_without_agent_ids_empty_roster(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.create.empty@example.com")
    thread_id = await _create_thread(client, token, auth_headers)

    resp = await client.get(
        f"/api/v1/chat/threads/{thread_id}/agents", headers=auth_headers(token)
    )
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_create_thread_with_unknown_agent_id_400(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.create.unknown@example.com")
    resp = await client.post(
        "/api/v1/chat/threads",
        headers=auth_headers(token),
        json={"title": "t", "agent_ids": [str(uuid.uuid4())]},
    )
    assert resp.status_code == 400


# ── GET list ────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_thread_agents_unowned_thread_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("ta.list.own@example.com")
    token_other = await register_and_login("ta.list.other@example.com")
    thread_id = await _create_thread(client, token_owner, auth_headers)

    resp = await client.get(
        f"/api/v1/chat/threads/{thread_id}/agents", headers=auth_headers(token_other)
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_thread_agents_nonexistent_thread_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.list.nope@example.com")
    resp = await client.get(
        f"/api/v1/chat/threads/{uuid.uuid4()}/agents",
        headers=auth_headers(token),
    )
    assert resp.status_code == 404


# ── POST add (singular) ─────────────────────────────────────


@pytest.mark.asyncio
async def test_add_agent_to_thread_idempotent(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.add.idempo@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    agent_id = await _create_agent(client, token, auth_headers, cred_id)
    thread_id = await _create_thread(client, token, auth_headers)

    first = await client.post(
        f"/api/v1/chat/threads/{thread_id}/agents/{agent_id}",
        headers=auth_headers(token),
    )
    assert first.status_code == 204

    listing = await client.get(
        f"/api/v1/chat/threads/{thread_id}/agents", headers=auth_headers(token)
    )
    assert listing.status_code == 200
    assert [a["id"] for a in listing.json()] == [agent_id]

    second = await client.post(
        f"/api/v1/chat/threads/{thread_id}/agents/{agent_id}",
        headers=auth_headers(token),
    )
    assert second.status_code == 204
    listing2 = await client.get(
        f"/api/v1/chat/threads/{thread_id}/agents", headers=auth_headers(token)
    )
    assert len(listing2.json()) == 1


@pytest.mark.asyncio
async def test_add_unknown_agent_400(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.add.unknown@example.com")
    thread_id = await _create_thread(client, token, auth_headers)
    resp = await client.post(
        f"/api/v1/chat/threads/{thread_id}/agents/{uuid.uuid4()}",
        headers=auth_headers(token),
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_add_inactive_agent_400(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.add.inactive@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    agent_id = await _create_agent(
        client, token, auth_headers, cred_id, is_active=False
    )
    thread_id = await _create_thread(client, token, auth_headers)

    resp = await client.post(
        f"/api/v1/chat/threads/{thread_id}/agents/{agent_id}",
        headers=auth_headers(token),
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_add_private_other_user_agent_403(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("ta.add.priv.own@example.com")
    token_other = await register_and_login("ta.add.priv.other@example.com")
    cred_id = await _create_llm_credential(client, token_owner, auth_headers)
    agent_id = await _create_agent(
        client, token_owner, auth_headers, cred_id, is_public=False
    )
    thread_id = await _create_thread(client, token_other, auth_headers)

    resp = await client.post(
        f"/api/v1/chat/threads/{thread_id}/agents/{agent_id}",
        headers=auth_headers(token_other),
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_add_agent_unowned_thread_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("ta.add.unown.own@example.com")
    token_other = await register_and_login("ta.add.unown.other@example.com")
    cred_id = await _create_llm_credential(client, token_other, auth_headers)
    agent_id = await _create_agent(client, token_other, auth_headers, cred_id)
    thread_id = await _create_thread(client, token_owner, auth_headers)

    resp = await client.post(
        f"/api/v1/chat/threads/{thread_id}/agents/{agent_id}",
        headers=auth_headers(token_other),
    )
    assert resp.status_code == 404


# ── DELETE remove (singular) ────────────────────────────────


@pytest.mark.asyncio
async def test_remove_agent_from_thread_idempotent(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.remove.idempo@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    agent_id = await _create_agent(client, token, auth_headers, cred_id)
    thread_id = await _create_thread(client, token, auth_headers, agent_ids=[agent_id])

    first = await client.delete(
        f"/api/v1/chat/threads/{thread_id}/agents/{agent_id}",
        headers=auth_headers(token),
    )
    assert first.status_code == 204

    listing = await client.get(
        f"/api/v1/chat/threads/{thread_id}/agents", headers=auth_headers(token)
    )
    assert listing.json() == []

    second = await client.delete(
        f"/api/v1/chat/threads/{thread_id}/agents/{agent_id}",
        headers=auth_headers(token),
    )
    assert second.status_code == 204


@pytest.mark.asyncio
async def test_remove_agent_unowned_thread_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("ta.remove.unown.own@example.com")
    token_other = await register_and_login("ta.remove.unown.other@example.com")
    cred_id = await _create_llm_credential(client, token_owner, auth_headers)
    agent_id = await _create_agent(client, token_owner, auth_headers, cred_id)
    thread_id = await _create_thread(
        client, token_owner, auth_headers, agent_ids=[agent_id]
    )

    resp = await client.delete(
        f"/api/v1/chat/threads/{thread_id}/agents/{agent_id}",
        headers=auth_headers(token_other),
    )
    assert resp.status_code == 404


# ── PUT replace (bulk) ──────────────────────────────────────


@pytest.mark.asyncio
async def test_replace_thread_agents_full_swap(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.put.swap@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    a1 = await _create_agent(client, token, auth_headers, cred_id, name="A1")
    a2 = await _create_agent(client, token, auth_headers, cred_id, name="A2")
    a3 = await _create_agent(client, token, auth_headers, cred_id, name="A3")

    thread_id = await _create_thread(client, token, auth_headers, agent_ids=[a1, a2])

    resp = await client.put(
        f"/api/v1/chat/threads/{thread_id}/agents",
        headers=auth_headers(token),
        json={"agent_ids": [a2, a3]},
    )
    assert resp.status_code == 200
    new_ids = {a["id"] for a in resp.json()}
    assert new_ids == {a2, a3}

    listing = await client.get(
        f"/api/v1/chat/threads/{thread_id}/agents", headers=auth_headers(token)
    )
    assert {a["id"] for a in listing.json()} == {a2, a3}


@pytest.mark.asyncio
async def test_replace_thread_agents_empty_clears(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.put.clear@example.com")
    cred_id = await _create_llm_credential(client, token, auth_headers)
    agent_id = await _create_agent(client, token, auth_headers, cred_id)
    thread_id = await _create_thread(client, token, auth_headers, agent_ids=[agent_id])

    resp = await client.put(
        f"/api/v1/chat/threads/{thread_id}/agents",
        headers=auth_headers(token),
        json={"agent_ids": []},
    )
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_replace_thread_agents_unknown_id_400(
    client: AsyncClient, register_and_login, auth_headers
):
    token = await register_and_login("ta.put.unknown@example.com")
    thread_id = await _create_thread(client, token, auth_headers)
    resp = await client.put(
        f"/api/v1/chat/threads/{thread_id}/agents",
        headers=auth_headers(token),
        json={"agent_ids": [str(uuid.uuid4())]},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_replace_thread_agents_unowned_thread_404(
    client: AsyncClient, register_and_login, auth_headers
):
    token_owner = await register_and_login("ta.put.unown.own@example.com")
    token_other = await register_and_login("ta.put.unown.other@example.com")
    thread_id = await _create_thread(client, token_owner, auth_headers)

    resp = await client.put(
        f"/api/v1/chat/threads/{thread_id}/agents",
        headers=auth_headers(token_other),
        json={"agent_ids": []},
    )
    assert resp.status_code == 404


# ── Auth ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_thread_agents_endpoints_require_auth(client: AsyncClient):
    tid = str(uuid.uuid4())
    aid = str(uuid.uuid4())

    resp = await client.get(f"/api/v1/chat/threads/{tid}/agents")
    assert resp.status_code in {401, 403}

    resp = await client.put(
        f"/api/v1/chat/threads/{tid}/agents", json={"agent_ids": []}
    )
    assert resp.status_code in {401, 403}

    resp = await client.post(f"/api/v1/chat/threads/{tid}/agents/{aid}")
    assert resp.status_code in {401, 403}

    resp = await client.delete(f"/api/v1/chat/threads/{tid}/agents/{aid}")
    assert resp.status_code in {401, 403}
