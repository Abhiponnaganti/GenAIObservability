# GenAI Observability Platform

GenAI Observability Platform is a local observability system for GenAI and agent workflows. It records synthetic GenAI activity as structured spans, stores those spans in ClickHouse, exposes trace and analytics APIs through FastAPI, and renders the results in a React dashboard.

| Field | Value |
| --- | --- |
| Project Type | Local observability platform |
| Primary Language | Python |
| Storage | ClickHouse |
| Backend | FastAPI |
| Frontend | React, TypeScript, Vite |
| Tracing | OpenTelemetry-style spans |
| Deployment | Docker Compose |
| Status | Finished local demo |
| Supported Providers | Synthetic provider/model labels, no live provider keys required |

## What this project does

The platform observes GenAI applications rather than generating AI responses.

A normal LLM request is not one operation. It may include retrieval, document lookup, tool calls, model inference, guardrail checks, and response generation. Each of those steps can be represented as a span with timing, status, token usage, model metadata, tool metadata, and error fields.

Instead of only logging text, this project records structured telemetry. The spans are stored in ClickHouse, queried by FastAPI, aggregated into latency/cost/error views, and visualized in a dashboard.

## Request Lifecycle

```text
User Prompt
    |
    v
HTTP Request
    |
    v
Retrieval
    |
    v
Document Lookup
    |
    v
Tool Call
    |
    v
LLM Inference
    |
    v
Guardrail
    |
    v
Response
    |
    v
ClickHouse
    |
    v
Analytics API
    |
    v
Dashboard
```

| Stage | What happens |
| --- | --- |
| User Prompt | The synthetic workload starts with a prompt-like request and route. The route controls the rough shape of the trace, such as chat, RAG answer, research agent, support agent, or summarization. |
| HTTP Request | A root request span is created. It owns the trace ID and becomes the parent for retrieval, tool, model, guardrail, and response spans. |
| Retrieval | Retrieval spans simulate vector search or context lookup. These spans carry route and tool metadata so slow retrieval can be separated from slow model inference. |
| Document Lookup | Child spans under retrieval model individual document lookups. This makes the trace tree useful instead of showing retrieval as one opaque block. |
| Tool Call | Agent routes may call tools such as search, SQL, calculator, ticket lookup, or policy lookup. Tool spans include tool names, arguments, timing, and injected failure metadata. |
| LLM Inference | Model spans carry input tokens, output tokens, model name, duration, and estimated cost. Analytics aggregate cost and token usage from these spans. |
| Guardrail | Guardrail spans simulate policy or answer checks. Failed guardrails become part of the same trace rather than a separate log line. |
| Response | The final response span closes the request flow. If the request failed late, the response span can carry the failure status. |
| ClickHouse | Every span is inserted as a flat row. Flat storage keeps analytical scans and percentile queries fast. |
| Analytics API | FastAPI reconstructs trace trees and runs aggregate queries for latency, cost, errors, summaries, and failure groups. |
| Dashboard | React renders trace lists, waterfalls, span details, analytics charts, and recurring failure groups. |

## Architecture

```text
                                optional live path
                           +------------------------+
                           |      Demo Agent        |
                           | synthetic instrumented |
                           | workload               |
                           +-----------+------------+
                                       |
                                       | OTLP
                                       v
                           +------------------------+
                           | OpenTelemetry Collector|
                           | optional ingestion     |
                           +-----------+------------+
                                       |
                                       | collector output may need mapping
                                       v
+--------------------+       +----------------------+       +----------------------+
| Seeder             | ----> | ClickHouse           | <---- | FastAPI Backend      |
| batched local data |       | spans table          |       | query APIs           |
+--------------------+       +----------------------+       +----------+-----------+
                                                                     |
                                                                     | JSON
                                                                     v
                                                          +----------------------+
                                                          | React Dashboard      |
                                                          | trace and analytics  |
                                                          +----------------------+
```

| Component | Responsibility | Key Technologies |
| --- | --- | --- |
| Seeder | Generates repeatable synthetic traces and inserts them directly into the dashboard table. This is the reliable path for local demos and scale runs. | Python, clickhouse-connect |
| Demo Agent | Emits instrumented synthetic requests through the collector path. This shows how a live service could produce spans. | Python, OpenTelemetry SDK |
| OpenTelemetry Collector | Optional ingestion path for OTLP spans. Collector schemas can vary, so mapping may be needed before using the dashboard table. | OpenTelemetry Collector |
| ClickHouse | Stores raw spans and runs aggregate queries over timing, status, model, route, tool, token, cost, and error fields. | ClickHouse MergeTree |
| FastAPI Backend | Exposes health, trace, analytics, stats, and failure grouping APIs. It creates fresh ClickHouse clients per query to avoid concurrent session reuse. | FastAPI, Pydantic, clickhouse-connect |
| React Dashboard | Provides the interactive trace explorer, waterfall view, analytics panels, and failure group cards. | React, TypeScript, Recharts |

## Repository Layout

```text
.
├── backend/
│   ├── app/
│   │   ├── db/
│   │   ├── models/
│   │   ├── routers/
│   │   └── services/
│   ├── Dockerfile
│   └── requirements.txt
├── demo-agent/
├── docs/
│   └── screenshots/
├── frontend/
│   ├── public/
│   └── src/
│       ├── api/
│       ├── components/
│       ├── pages/
│       ├── styles/
│       ├── types/
│       └── utils/
├── otel-collector/
├── scripts/
├── docker-compose.yml
└── Makefile
```

| Path | What lives there | Why it exists |
| --- | --- | --- |
| `backend/app/db/` | ClickHouse connection handling and schema SQL. | Keeps database setup and query execution separate from API routes. |
| `backend/app/models/` | Pydantic response models. | Documents the API contract and validates returned data shapes. |
| `backend/app/routers/` | FastAPI route definitions. | Keeps HTTP concerns thin and delegates query work to services. |
| `backend/app/services/` | Trace reconstruction, summary stats, analytics queries, and failure grouping. | Holds the backend behavior that is independent of HTTP routing. |
| `demo-agent/` | A small instrumented workload that can emit OTLP spans. | Demonstrates the live instrumentation path without requiring real provider calls. |
| `docs/` | Interview notes and screenshot placeholders. | Keeps public project materials outside source code. |
| `frontend/src/api/` | Browser API client. | Centralizes backend URL handling and fetch behavior. |
| `frontend/src/components/` | Reusable visual components such as charts, span tree, waterfall, and failure cards. | Keeps page files focused on workflow and state. |
| `frontend/src/pages/` | Trace Explorer, Trace Detail, Analytics, and Failure Groups. | Maps directly to the main dashboard views. |
| `frontend/src/types/` | TypeScript types matching backend responses. | Keeps frontend data use explicit and safer to refactor. |
| `frontend/src/utils/` | Number, cost, duration, percent, and date formatting helpers. | Makes observability metrics readable at small and large scale. |
| `otel-collector/` | Collector configuration for OTLP ingestion. | Keeps the optional live path reproducible. |
| `scripts/` | Local seed and load generation scripts. | Provides repeatable data without external dependencies. |

## Data Model

### Trace and span basics

A trace represents one request through the system. A span represents one timed operation inside that request, such as retrieval, document lookup, tool call, model inference, guardrail check, or final response.

`parent_span_id` links spans together. The backend uses `span_id` and `parent_span_id` to rebuild a tree from flat rows. This gives the dashboard both a nested span tree and a waterfall timeline.

ClickHouse stores the spans as flat rows because the most common operations are analytical scans: count traces, compute percentiles, group errors, sum tokens, and aggregate cost. Tree reconstruction happens only when a trace detail view is requested.

### Important columns

| Column | Meaning | Used by |
| --- | --- | --- |
| `trace_id` | Shared identifier for all spans in one request. | Trace list, trace detail, analytics, failure grouping |
| `span_id` | Unique identifier for one span. | Trace reconstruction |
| `parent_span_id` | Parent span reference. Empty for root spans. | Span tree and waterfall depth |
| `name` | Human-readable operation name. | Trace tables, span tree, waterfall |
| `start_time`, `end_time` | Span timing boundaries. | Duration, ordering, waterfall offsets |
| `duration_ms` | Span duration in milliseconds. | Latency analytics and waterfall widths |
| `status_code` | Span status, usually `OK` or `ERROR`. | Trace status, failed trace filtering, error analytics |
| `span_type` | Logical category such as `request`, `retrieval`, `tool`, `llm`, `guardrail`, or `response`. | Charts, filtering, cost isolation |
| `gen_ai_request_model` | Requested model for GenAI operations. | Model filters, cost analytics, error grouping |
| `input_tokens`, `output_tokens`, `total_tokens` | Token counts for model spans. | Token analytics and cost estimation |
| `estimated_cost_usd` | Approximate model cost calculated from local rates. | Cost analytics and trace summary |
| `route` | Simulated application route. | Route filters, latency grouping, failure grouping |
| `tool_name`, `tool_args` | Tool metadata for agent spans. | Tool debugging and failure grouping |
| `error_type`, `error_message` | Deterministic failure metadata. | Error breakdowns, failed trace detail, failure groups |
| `attributes` | Raw JSON attributes. | Span detail inspection |
| `is_demo` | Marks generated demo data. | Safe local reset and cleanup |

## Backend

| Layer | Responsibility |
| --- | --- |
| API layer | Defines HTTP routes and response models. Routes stay thin and call service functions. |
| Services | Own trace reconstruction, analytics queries, stats, and failure grouping. |
| Database layer | Creates ClickHouse clients, initializes schema, executes queries, and converts ClickHouse failures into backend errors. |
| Analytics | Runs ClickHouse aggregations for latency, token usage, estimated cost, and errors. |
| Failure grouping | Builds deterministic signatures for failed traces and returns grouped examples. |
| Trace reconstruction | Fetches spans for one trace, links children to parents, computes relative timings, and returns both flat spans and a tree. |

The backend intentionally creates a fresh ClickHouse client for each query through a context manager. This avoids sharing one ClickHouse session across simultaneous dashboard requests.

## Frontend

| View | Question it answers |
| --- | --- |
| Dashboard shell | Is the backend healthy, how much data exists, and what are the top-level trace metrics? |
| Trace Explorer | Which traces happened recently, and which ones match a status, model, route, or error filter? |
| Trace Detail | What happened inside one request, which span failed, and where time was spent? |
| Span Waterfall | How do span timings overlap, and which operations dominate total latency? |
| Analytics | Which span types, routes, models, prompts, users, or days drive latency, cost, tokens, and errors? |
| Failure Groups | Which failures repeat, and which example traces should be inspected first? |

The frontend keeps trace lists capped so the browser remains responsive even when ClickHouse contains a large dataset. Aggregates come from backend queries instead of loading every span into the browser.

## Analytics

| Area | How it works |
| --- | --- |
| Latency | ClickHouse computes p50, p95, p99, average, and max duration from `duration_ms`. Grouping can be by span type, model, route, or tool. |
| Percentiles | p95 and p99 show tail behavior that averages hide. This matters for LLM and agent systems because a small number of slow retrievals, tools, or model calls can dominate user experience. |
| Token usage | Token fields are summed from model spans. This avoids double counting request spans that only describe the full trace. |
| Estimated cost | The seeder assigns model costs from a local price map and stores `estimated_cost_usd` on model spans. Cost analytics sum that field by model, route, prompt, user, or day. |
| Error breakdowns | Error queries select spans with `status_code = 'ERROR'`, group them by error type, tool, route, or model, and count affected traces. |

## Failure Grouping

Failure grouping is deterministic and local.

```text
failed traces
    |
    v
extract error type, failing span type, tool, model, route, span sequence
    |
    v
build signature
    |
    v
group matching traces
    |
    v
return label, count, percentage, examples, debug hint
```

Failed traces are selected by finding trace IDs with at least one `ERROR` span. For each failed trace, the backend looks at error type, failing span type, tool name, model, route, and a rough ordered sequence of span types. Those fields become a stable signature.

The result is not machine learning and not incident automation. It is a practical way to turn many failed traces into a smaller set of recurring failure patterns, each with example trace IDs for inspection.

## API Overview

| Endpoint | Purpose | Returns |
| --- | --- | --- |
| `GET /health` | Check backend and ClickHouse readiness. | Status, ClickHouse flag, database name, table readiness |
| `GET /api/traces` | List recent traces with filters and sorting. | Trace summaries |
| `GET /api/traces/{trace_id}` | Inspect one trace. | Trace summary, flat spans, reconstructed span tree |
| `GET /api/stats/summary` | Populate dashboard summary cards. | Total traces, spans, failures, tokens, cost, p95 duration, model and route counts |
| `GET /api/analytics/latency` | Compare latency across a selected grouping. | Count, p50, p95, p99, average, max |
| `GET /api/analytics/cost` | Compare token and cost usage. | Trace count, token totals, estimated cost |
| `GET /api/analytics/errors` | Compare failure categories. | Error counts, affected traces, failure percentages, example trace |
| `GET /api/clusters/failures` | Inspect recurring failure groups. | Cluster label, count, percentage, affected dimensions, example traces, debug hint |

## Running Locally

Start from the repository root.

```bash
docker compose down -v
```

Removes old containers and volumes. This is useful when resetting ClickHouse credentials or clearing old demo data.

```bash
docker compose up --build
```

Builds and starts ClickHouse, FastAPI, and the React dashboard. The frontend is served at `http://localhost:5173`.

In a second terminal:

```bash
make health
```

Calls the backend health endpoint and confirms ClickHouse/table readiness.

```bash
make seed-rich
```

Creates a local virtual environment for the seeder if needed, installs the ClickHouse client dependency, resets demo rows, and inserts a useful synthetic dataset.

```bash
make counts
```

Queries ClickHouse directly and prints total spans, total traces, failed traces, and estimated cost.

Optional commands:

```bash
make seed
make seed-large
make latency
make cost
make failures
```

`make seed` creates a smaller dataset. `make seed-large` targets a larger local span count. The analytics commands query ClickHouse or FastAPI directly for quick checks.

## Demo

1. Open `http://localhost:5173`.
2. Open Trace Explorer.
3. Select `ERROR` in the status filter.
4. Open a failed trace.
5. Inspect the waterfall and compare span timings.
6. Select failed spans and inspect their attributes.
7. Open Analytics.
8. Compare p95 latency by span type, model, route, or tool.
9. Review token and estimated cost breakdowns.
10. Open Failure Groups.
11. Inspect recurring failures and open example traces.

## Screenshots

### Trace Explorer

Placeholder: `docs/screenshots/trace-explorer.png`

### Trace Detail

Placeholder: `docs/screenshots/trace-detail.png`

### Analytics

Placeholder: `docs/screenshots/analytics.png`

### Failure Groups

Placeholder: `docs/screenshots/failure-groups.png`
