# AI Incident Investigator

An evidence-grounded incident investigation service that collects logs, metrics, deployment
history, and similar past incidents before producing a root-cause analysis. It supports a
deterministic offline mode for development and an OpenAI-backed mode for deployed environments.

This repository is a production-oriented reference implementation. Its JSON files simulate
Splunk/OpenSearch, Prometheus, a deployment platform, and an incident knowledge base; the adapter
boundaries are designed to be replaced with real integrations.

## What is production-ready now

- Strict Pydantic request and response contracts with size, format, severity, and timezone checks
- Reusable LangGraph investigation service shared by HTTP and CLI interfaces
- FastAPI endpoint with API-key authentication, request IDs, safe error responses, and body limit
- Liveness/readiness probes and Prometheus-compatible process counters
- JSON structured logs without prompt/evidence dumps or secret values
- Evidence-source degradation: missing sources appear as warnings instead of false success
- LLM timeout/retry configuration and a clear failed-analysis fallback
- Prompt-injection boundary that labels logs and retrieved content as untrusted evidence
- Explicit, stable offline embeddings; semantic embeddings are opt-in instead of a silent fallback
- Idempotent Chroma synchronization that updates records and removes stale incidents
- Non-root, read-only container configuration with a dedicated persistent data volume
- Pinned runtime dependencies, CI lint/format/test gates, and automated coverage enforcement
- Security and deployment guidance

## Architecture

```mermaid
flowchart TD
    A["Alert: API or CLI"] --> V["Pydantic validation"]
    V --> L["Retrieve recent logs"]
    L --> T["Severity triage"]
    T -->|"P3/P4 and fewer than 2 errors"| Q["Low-severity summary"]
    T -->|"P1/P2 or at least 2 errors"| M["Retrieve metrics"]
    M --> D["Retrieve deployments"]
    D --> R["Search historical incidents"]
    R --> TL["Build UTC timeline"]
    TL --> AI["Evidence-grounded LLM analysis"]
    AI --> O["Validated result"]
    Q --> O
```

The current adapters read local JSON files:

- `tools/log_retriever.py` → Splunk/OpenSearch replacement point
- `tools/metrics_tool.py` → Prometheus/AppDynamics replacement point
- `tools/deployment_tool.py` → Argo CD/GitHub/Spinnaker replacement point
- `vector_store/chroma_store.py` → incident knowledge-base retrieval

## Quick start: offline mode

The offline mode performs no paid or external LLM call.

```bash
cd AI-Incident-Investigator
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp -n .env.example .env
python main.py
```

For a machine-readable response:

```bash
python main.py --json
```

To investigate a custom alert:

```bash
python main.py --alert-file alert.json --json
```

The alert must follow this contract:

```json
{
  "alert_id": "pagerduty-PABC123",
  "title": "Payment service p95 latency exceeded 500 ms",
  "description": "Latency reached 2500 ms and the error rate reached 10%.",
  "service": "payment-service",
  "severity": "P1",
  "timestamp": "2026-06-20T10:07:00Z"
}
```

`severity` must be `P1`, `P2`, `P3`, or `P4`, and `timestamp` must contain a timezone.

## Run the API locally

```bash
source .venv/bin/activate
uvicorn api:app --host 127.0.0.1 --port 8000 --reload
```

OpenAPI documentation is available at `http://127.0.0.1:8000/docs` outside production.

Submit an investigation:

```bash
curl --fail-with-body \
  -X POST http://127.0.0.1:8000/v1/investigations \
  -H 'Content-Type: application/json' \
  -H 'X-Request-ID: local-test-001' \
  -d '{
    "alert_id": "local-test-001",
    "title": "Payment service latency is high",
    "description": "p95 latency and error rate exceeded their objectives.",
    "service": "payment-service",
    "severity": "P1",
    "timestamp": "2026-06-20T10:07:00Z"
  }'
```

When `API_KEY` is configured, also send:

```bash
-H "Authorization: Bearer ${API_KEY}"
```

Health and monitoring endpoints:

- `GET /health/live` — process liveness
- `GET /health/ready` — required data and LLM configuration
- `GET /metrics` — Prometheus text format; API-key protected when configured

## Configure a real LLM

Edit `.env` or inject equivalent secrets through the deployment platform:

```dotenv
USE_MOCK_LLM=false
OPENAI_API_KEY=your-secret-from-a-managed-secret-store
OPENAI_MODEL=gpt-4o-mini
```

The key must never be committed. LLM requests have a configurable timeout and bounded retry count.
The service returns `status=degraded` and an explicit warning if analysis fails after evidence has
been collected.

## Retrieval modes

The default is a stable 384-dimensional local hashing vectorizer:

```dotenv
EMBEDDING_PROVIDER=local-hashing
```

It is fast, deterministic, and fully offline, but lexical rather than truly semantic. To use the
Sentence Transformers provider:

```bash
python -m pip install -r requirements-embeddings.txt
```

```dotenv
EMBEDDING_PROVIDER=sentence-transformers
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

Provider names are included in Chroma collection names so changing embedding dimensions cannot
silently corrupt an existing collection. Incident records are upserted on initialization and
records removed from the source file are removed from the collection.

## Configuration

| Variable | Default | Production note |
|---|---:|---|
| `APP_ENV` | `development` | Set to `production`; this makes `API_KEY` mandatory |
| `LOG_LEVEL` | `INFO` | Use `INFO` normally; avoid evidence in logs |
| `API_KEY` | empty | Required in production; store in a secret manager |
| `USE_MOCK_LLM` | `true` | Set to `false` for real analysis |
| `OPENAI_API_KEY` | empty | Required when real LLM mode is enabled |
| `OPENAI_MODEL` | `gpt-4o-mini` | Pin/change through deployment configuration |
| `LLM_TIMEOUT_SECONDS` | `30` | Allowed range: 1–300 seconds |
| `LLM_MAX_RETRIES` | `2` | Allowed range: 0–10 |
| `EMBEDDING_PROVIDER` | `local-hashing` | Or `sentence-transformers` |
| `VECTOR_DB_PATH` | `vector_store/chroma_db` | Mount durable writable storage in containers |
| `RAG_TOP_K` | `3` | Allowed range: 1–20 |
| `MAX_LOG_RECORDS` | `50` | Hard cap: 1,000 records |
| `MAX_EVIDENCE_CHARS` | `50000` | Bounds the evidence sent in one LLM request |

All relative paths are resolved against the repository directory, not the caller's current
directory. This prevents production behavior from changing based on where the process starts.

## Test and verify

```bash
ruff check .
ruff format --check .
pytest --cov --cov-report=term-missing --cov-fail-under=65
```

The suite covers validation, severity routing, UTC timeline construction, health endpoints,
request IDs, the HTTP investigation path, metrics, and an end-to-end RAG workflow. GitHub Actions
runs the same gates on pushes and pull requests.

## Container deployment

1. Create `.env` from `.env.example`, or review the existing `.env` without overwriting it.
2. Set a strong `API_KEY` and set `APP_ENV=production`.
3. Set LLM credentials or intentionally keep `USE_MOCK_LLM=true` for a smoke test.
4. Build and start the service.
5. Check readiness before sending traffic.

```bash
docker compose up --build -d
curl --fail http://127.0.0.1:8000/health/ready
```

The container runs as a non-root user, uses a read-only root filesystem, disables privilege
escalation, and writes only to the named Chroma volume. The image intentionally uses one worker
because embedded Chroma is process-local. Scale behind an external/shared vector database and a
durable job system rather than adding local workers blindly.

## Production rollout checklist

1. Replace each JSON adapter with authenticated, timeout-bounded clients for the real platforms.
2. Put the API behind TLS, workload identity, network policy, rate limiting, and an ingress body
   limit. API-key auth is a baseline, not enterprise identity.
3. Move Chroma to an approved durable/shared retrieval service if multiple replicas are required.
4. Add a durable investigation/job database and idempotency key store before accepting webhooks at
   scale; the current HTTP execution is synchronous.
5. Add organization-specific redaction before logs or incident data cross an LLM boundary.
6. Add OpenTelemetry traces and export the included counters to the monitoring platform.
7. Build a retrieval and RCA evaluation dataset. Track Recall@K, citation correctness, unsupported
   claims, latency, token usage, and cost before changing prompts/models.
8. Add human approval for every remediation action. This service intentionally recommends actions
   but never executes them.
9. Run image/dependency scanning, generate an SBOM, sign the image, and establish dependency update
   automation.
10. Load-test with realistic evidence volume and define SLOs, retry policy, queue limits, and alerting.

## Important limitations

- The included data is simulated and does not prove integration with real observability systems.
- The default local embedding is lexical; install the optional semantic provider or use a managed
  embedding service for higher-quality retrieval.
- LLM output is evidence-grounded by instruction but remains probabilistic. It must be evaluated
  and reviewed by an incident commander.
- The API runs investigations synchronously. Long-running, high-volume production workloads need a
  queue, durable state, cancellation, and callback/polling semantics.
- In-process counters reset on restart. Use a metrics collector or OpenTelemetry backend for durable
  monitoring.

See `SECURITY.md` for the security model and required deployment controls.
