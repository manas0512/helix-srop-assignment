# Helix SROP - AI Support Concierge

Stateful RAG Orchestration Pipeline for the Helix support take-home. The app exposes session, chat, trace, and health endpoints; persists session state in SQLite; stores documentation chunks in Chroma; and routes user messages between knowledge, account, and smalltalk flows.

## Setup

```bash
git clone <your-repo>
cd helix-srop-assignment
uv sync
cp .env.example .env
```

Fill `.env` with an OpenRouter key:

```env
OPENAI_API_KEY=your-openrouter-api-key
OPENAI_BASE_URL=https://openrouter.ai/api/v1
OPENAI_MODEL=openai/gpt-oss-120b:free
```

Then run:

```bash
uv run python -m app.rag.ingest --path docs/
uv run uvicorn app.main:app --reload
```

Health check:

```bash
curl http://127.0.0.1:8000/healthz
```

## Quick Test

```bash
SESSION=$(curl -s -X POST http://127.0.0.1:8000/v1/sessions \
  -H "Content-Type: application/json" \
  -d '{"user_id": "u_demo", "plan_tier": "pro"}' | jq -r .session_id)

curl -s -X POST "http://127.0.0.1:8000/v1/chat/$SESSION" \
  -H "Content-Type: application/json" \
  -d '{"content": "show my recent builds"}' | jq .
```

PowerShell equivalent:

```powershell
$session = Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/v1/sessions `
  -ContentType "application/json" `
  -Body '{"user_id":"u_demo","plan_tier":"pro"}'

$chat = Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8000/v1/chat/$($session.session_id)" `
  -ContentType "application/json" `
  -Body '{"content":"show my recent builds"}'

$chat | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri "http://127.0.0.1:8000/v1/traces/$($chat.trace_id)" |
  ConvertTo-Json -Depth 5
```

## Architecture

```text
POST /v1/chat/{session_id}
        |
        v
+-----------------------------+
| SROP Pipeline               |
| 1. Load SQLite session      |
| 2. Build user context       |
| 3. Route through LLM tools  |
| 4. Persist state + trace    |
+-------------+---------------+
              |
      +-------+--------+
      v                v
Knowledge flow    Account flow
search_docs()     get_recent_builds()
Chroma docs       get_account_status()
```

## Design Decisions

### State Persistence

I used an explicit `SessionState` Pydantic model serialized into the `sessions.state` JSON column. This keeps durable state small and easy to inspect while preserving the required `user_id`, `plan_tier`, `last_agent`, and `turn_count` across process restarts.

### Chunking Strategy

The ingest CLI uses fixed-size overlapping character chunks. This is simple, deterministic, and enough for the small Helix markdown corpus; the overlap keeps local context around chunk boundaries.

### Vector Store

I chose Chroma with a local persistent directory because it is lightweight for local development, easy to reset, and supports metadata filtering for product areas.

### LLM Provider

This implementation uses OpenRouter's OpenAI-compatible API with `openai/gpt-oss-120b:free`. The original assignment asks for Google ADK `AgentTool`; this repo currently uses OpenAI-compatible tool calling instead. That is the main architectural deviation.

## API

- `POST /v1/sessions` creates a session.
- `POST /v1/chat/{session_id}` sends one user message and returns `reply`, `routed_to`, and `trace_id`.
- `GET /v1/traces/{trace_id}` returns the persisted trace row.
- `GET /healthz` returns service health.

## Testing

```bash
uv run pytest -q
```

Current local result:

```text
3 passed, 2 skipped
```

## Known Limitations

- The required Google ADK `AgentTool` pattern is not implemented; routing uses OpenRouter/OpenAI-compatible tool calls.
- Trace rows include route and latency, but `tool_calls` and retrieved chunk IDs are not yet rich enough for full debugging.
- Knowledge answers need stronger citation formatting with real retrieved chunk IDs.
- RAG ingest uses simple fixed-size chunking rather than heading-aware chunking.
- No extensions are implemented.

## Loom Demo Script

1. Start the server with `uv run uvicorn app.main:app --reload`.
2. Create a session with `plan_tier=pro`.
3. Ask `show my account status` and show it routes to `account`.
4. Ask a docs question like `How do I rotate a deploy key?` and show it routes to `knowledge`.
5. Stop and restart `uvicorn`.
6. Send `What is my plan tier?` in the same session and show the app still knows `pro`.
7. Open `/v1/traces/{trace_id}` for one turn.

## Time Spent

| Phase | Time |
|-------|------|
| FastAPI routes + DB wiring | 45 min |
| OpenRouter model integration | 30 min |
| RAG ingest + search_docs | 45 min |
| Orchestration + state persistence | 60 min |
| Tests and endpoint fixes | 30 min |
| README and submission cleanup | 20 min |
| Total | ~3h 50m |

## Extensions Completed

- [ ] E1: Idempotency
- [ ] E2: Escalation agent
- [ ] E3: Streaming SSE
- [ ] E4: Reranking
- [ ] E5: Guardrails
- [ ] E6: Docker
- [ ] E7: Eval harness
