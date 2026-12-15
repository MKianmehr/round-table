# Round Table

A multi-agent chat app. You create several AI agents, give each one a role and a model, and put a question to all of them. They take turns answering in one shared conversation, and each agent remembers what it learned about you for next time.

Built with FastAPI, LangGraph and Next.js.

## How a conversation runs

The turn-taking is a custom LangGraph `StateGraph`, not one of the prebuilt supervisor or swarm graphs. Three nodes loop until the rounds run out:

```mermaid
flowchart LR
    U([User message]) --> R[router]
    R -->|next speaker| C[compress]
    C --> S[speak]
    S --> R
    R -->|no rounds left| E([End])
    S -.->|after the chat| W[[ARQ worker: extract memories]]
    W -.-> M[(Postgres + pgvector)]
    S <-.->|recall / save| M
```

- **router** decides who speaks next. In `ordered` mode agents speak by priority. In `supervised` mode a small LLM picks the speaking order for each round, and the graph falls back to `ordered` if that call fails.
- **compress** keeps the shared transcript inside the context window. Past a threshold (30 messages by default) it removes the oldest messages and, when a summarizer model is available, replaces them with a summary.
- **speak** runs the current agent with its own model, prompt and tools, and streams the answer.

Conversation state is checkpointed in Postgres per thread, so a chat can be resumed.

## Memory

Agents have long-term memory in a LangGraph Store backed by pgvector.

- Shared facts about the user are visible to every agent the user owns.
- Episodic notes and preferences are private to one agent.
- Agents can call `recall`, `save_shared_user_fact` and `save_private_memory` as tools during a chat.
- After a chat ends, a background ARQ job reads the transcript, extracts durable facts with a small model, and classifies each one as shared or agent-private.
- New memories are compared with existing ones by similarity. A near-duplicate updates the existing row.

## Other things in the code

- **Bring your own key.** Each user stores their own OpenAI or Anthropic credentials. Keys are encrypted at column level with Fernet, and the encryption keys can be rotated.
- **Streaming.** The backend implements the Vercel AI SDK UI Message Stream Protocol, so the Next.js client renders tokens, tool calls and steps as they arrive.
- **Auth.** JWT access and refresh tokens, Argon2 password hashing.
- **Tests.** pytest suites for auth, agents, chat streaming and the round-table graph.

## Stack

| Layer | Tools |
|---|---|
| Backend | Python 3.13, FastAPI, SQLAlchemy (async), Alembic, Pydantic |
| Agents | LangGraph, LangChain, OpenAI and Anthropic models |
| Data | PostgreSQL 17 with pgvector, Redis |
| Background jobs | ARQ |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS, next-intl |
| Tooling | Docker Compose, Ruff, pre-commit |

## Run it locally

```bash
cp .env.example .env
# Generate a key and put it in SECURITY_ENCRYPTION_KEYS:
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

docker compose up
```

The API runs on `http://localhost:8000` and the web app on `http://localhost:3001`. Sign in with the superuser from `.env`, add an OpenAI or Anthropic key under LLM credentials, create two or more agents, and start a chat.

Long-term memory needs an OpenAI key for embeddings. Without one the app still works and memory is switched off.

## Layout

```
backend/src/
  graphs/round_table/   router, compress and speak nodes
  memory/               namespaces, reader, writer, extractor, agent tools
  chat/streaming/       UI message stream protocol
  llm/                  providers, credentials, model factory
  agents/  auth/  users/  workers/
frontend/src/app/       agents, chat, LLM credentials, admin
```
