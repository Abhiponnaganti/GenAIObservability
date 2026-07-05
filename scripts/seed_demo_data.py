#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import random
import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROUTES = ["/chat", "/rag/answer", "/agent/research", "/agent/support", "/summarize"]
MODELS = ["gpt-4o-mini", "gpt-4.1-mini", "claude-3-5-haiku", "llama-3.1-8b", "mistral-small"]
PROMPT_TEMPLATES = [
    "customer_support_v2",
    "rag_answer_default",
    "research_agent_v1",
    "summarizer_short",
    "code_assistant_v3",
]
TOOLS = ["vector_search", "web_search", "sql_query", "calculator", "ticket_lookup", "refund_policy_lookup"]
SERVICE_NAMES = ["demo-agent", "rag-service", "tool-executor", "model-gateway"]
FAILURE_TYPES = [
    "retrieval_timeout",
    "malformed_tool_args",
    "tool_unavailable",
    "rate_limit",
    "model_timeout",
    "guardrail_rejection",
    "hallucination_flag",
]
PRICE_PER_MILLION = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4.1-mini": (0.40, 1.60),
    "claude-3-5-haiku": (0.80, 4.00),
    "llama-3.1-8b": (0.05, 0.20),
    "mistral-small": (0.20, 0.60),
}
COLUMNS = [
    "trace_id",
    "span_id",
    "parent_span_id",
    "name",
    "kind",
    "service_name",
    "start_time",
    "end_time",
    "duration_ms",
    "status_code",
    "status_message",
    "span_type",
    "gen_ai_system",
    "gen_ai_request_model",
    "gen_ai_response_model",
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "estimated_cost_usd",
    "route",
    "user_id",
    "session_id",
    "prompt_template",
    "tool_name",
    "tool_args",
    "error_type",
    "error_message",
    "attributes",
    "is_demo",
]


@dataclass
class TraceContext:
    trace_id: str
    route: str
    model: str
    prompt_template: str
    user_id: str
    session_id: str
    failure_type: str | None
    failing_span_type: str | None
    failing_tool: str
    slow_trace: bool
    expensive_trace: bool


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed synthetic GenAI trace data into ClickHouse.")
    parser.add_argument("--traces", type=int, default=10000)
    parser.add_argument("--target-spans", type=int)
    parser.add_argument("--failure-rate", type=float, default=0.08)
    parser.add_argument("--batch-size", type=int, default=5000)
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--clickhouse-host", default="localhost")
    parser.add_argument("--clickhouse-port", type=int, default=8123)
    parser.add_argument("--clickhouse-user", default="default")
    parser.add_argument("--clickhouse-password", default="default")
    parser.add_argument("--database", default="genai_observability")
    parser.add_argument("--seed", type=int)
    return parser.parse_args()


def validate_identifier(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise ValueError(f"Unsafe ClickHouse identifier: {value}")
    return value


def connect(args: argparse.Namespace):
    import clickhouse_connect

    return clickhouse_connect.get_client(
        host=args.clickhouse_host,
        port=args.clickhouse_port,
        username=args.clickhouse_user,
        password=args.clickhouse_password,
        connect_timeout=10,
        send_receive_timeout=60,
    )


def init_schema(client: Any, database: str) -> None:
    validate_identifier(database)
    schema = Path(__file__).resolve().parents[1] / "backend" / "app" / "db" / "schema.sql"
    sql = schema.read_text(encoding="utf-8").replace("genai_observability", database)
    for statement in sql.split(";"):
        cleaned = statement.strip()
        if cleaned:
            client.command(cleaned)


def wait_for_mutations(client: Any, database: str, timeout_seconds: int = 120) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        result = client.query(
            """
            SELECT count()
            FROM system.mutations
            WHERE database = {database:String}
              AND table = 'spans'
              AND is_done = 0
            """,
            parameters={"database": database},
        )
        if result.result_rows and result.result_rows[0][0] == 0:
            return
        time.sleep(1)
    raise TimeoutError("Timed out waiting for ClickHouse demo-data reset mutation to finish.")


def reset_demo_data(client: Any, database: str) -> None:
    client.command(f"ALTER TABLE {database}.spans DELETE WHERE is_demo = 1")
    wait_for_mutations(client, database)


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    input_price, output_price = PRICE_PER_MILLION[model]
    return round((input_tokens / 1_000_000 * input_price) + (output_tokens / 1_000_000 * output_price), 6)


def span_id() -> str:
    return uuid.uuid4().hex[:16]


def trace_id() -> str:
    return uuid.uuid4().hex


def pick_tokens(route: str) -> tuple[int, int]:
    if route in {"/rag/answer", "/summarize"}:
        return random.randint(1000, 5000), random.randint(300, 1200)
    if route.startswith("/agent"):
        return random.randint(2000, 8000), random.randint(500, 2000)
    return random.randint(200, 900), random.randint(100, 500)


def service_for(span_type: str) -> str:
    if span_type in {"retrieval", "document_lookup"}:
        return "rag-service"
    if span_type == "tool":
        return "tool-executor"
    if span_type in {"llm", "guardrail"}:
        return "model-gateway"
    return "demo-agent"


def latency_multiplier(ctx: TraceContext, span_type: str) -> float:
    if not ctx.slow_trace:
        return 1.0
    if span_type in {"llm", "tool", "retrieval"}:
        return random.uniform(1.8, 3.5)
    return random.uniform(1.0, 1.5)


def scaled_duration(ctx: TraceContext, span_type: str, low: int, high: int) -> int:
    return int(random.randint(low, high) * latency_multiplier(ctx, span_type))


def choose_failure() -> tuple[str | None, str | None, str]:
    failure_type = random.choice(FAILURE_TYPES)
    if failure_type == "retrieval_timeout":
        return failure_type, "retrieval", "vector_search"
    if failure_type in {"malformed_tool_args", "tool_unavailable"}:
        return failure_type, "tool", random.choice(["sql_query", "calculator", "web_search", "ticket_lookup"])
    if failure_type in {"rate_limit", "model_timeout"}:
        return failure_type, "llm", ""
    return failure_type, random.choice(["guardrail", "response"]), ""


def error_message(error_type: str, tool: str, model: str) -> str:
    messages = {
        "retrieval_timeout": "Vector retrieval exceeded the configured 750 ms timeout.",
        "malformed_tool_args": f"Tool arguments failed validation for {tool or 'tool call'}.",
        "tool_unavailable": f"{tool or 'external tool'} returned an unavailable response.",
        "rate_limit": f"Provider rate limit hit for {model}.",
        "model_timeout": f"Model inference timed out for {model}.",
        "guardrail_rejection": "Safety guardrail rejected the generated answer.",
        "hallucination_flag": "Post-generation checker flagged unsupported claims.",
    }
    return messages[error_type]


def make_span(
    ctx: TraceContext,
    parent_id: str,
    name: str,
    span_type: str,
    start: datetime,
    duration_ms: int,
    tool_name: str = "",
    tool_args: str = "",
    input_tokens: int = 0,
    output_tokens: int = 0,
    fail: bool = False,
) -> dict[str, Any]:
    end = start + timedelta(milliseconds=duration_ms)
    status_code = "ERROR" if fail else "OK"
    error_type = ctx.failure_type if fail and ctx.failure_type else ""
    message = error_message(error_type, tool_name, ctx.model) if error_type else ""
    cost = estimate_cost(ctx.model, input_tokens, output_tokens) if input_tokens or output_tokens else 0.0
    attributes = {
        "app.route": ctx.route,
        "app.user_id": ctx.user_id,
        "app.session_id": ctx.session_id,
        "app.prompt_template": ctx.prompt_template,
        "gen_ai.operation.name": name,
        "synthetic": True,
    }
    if input_tokens or output_tokens:
        attributes.update(
            {
                "gen_ai.prompt": f"synthetic prompt for {ctx.prompt_template}",
                "gen_ai.completion": "synthetic completion omitted from dashboard payload",
            }
        )
    if error_type:
        attributes["error.type"] = error_type
    return {
        "trace_id": ctx.trace_id,
        "span_id": span_id(),
        "parent_span_id": parent_id,
        "name": name,
        "kind": "INTERNAL",
        "service_name": service_for(span_type),
        "start_time": start.replace(tzinfo=None),
        "end_time": end.replace(tzinfo=None),
        "duration_ms": float(duration_ms),
        "status_code": status_code,
        "status_message": message,
        "span_type": span_type,
        "gen_ai_system": "synthetic",
        "gen_ai_request_model": ctx.model if span_type in {"llm", "request"} else "",
        "gen_ai_response_model": ctx.model if span_type == "llm" else "",
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "estimated_cost_usd": cost,
        "route": ctx.route,
        "user_id": ctx.user_id,
        "session_id": ctx.session_id,
        "prompt_template": ctx.prompt_template,
        "tool_name": tool_name,
        "tool_args": tool_args,
        "error_type": error_type,
        "error_message": message,
        "attributes": json.dumps(attributes, separators=(",", ":")),
        "is_demo": 1,
    }


def generate_trace(days: int, failure_rate: float) -> tuple[list[dict[str, Any]], bool, bool]:
    route = random.choices(
        ROUTES,
        weights=[22, 28, 18, 18, 14],
        k=1,
    )[0]
    failure_type = None
    failing_span_type = None
    failing_tool = ""
    failed = random.random() < failure_rate
    slow_trace = not failed and random.random() < 0.035
    expensive_trace = not failed and random.random() < 0.025
    if failed:
        failure_type, failing_span_type, failing_tool = choose_failure()

    ctx = TraceContext(
        trace_id=trace_id(),
        route=route,
        model=random.choice(MODELS),
        prompt_template=random.choice(PROMPT_TEMPLATES),
        user_id=f"user_{random.randint(1, 250):03d}",
        session_id=f"sess_{uuid.uuid4().hex[:10]}",
        failure_type=failure_type,
        failing_span_type=failing_span_type,
        failing_tool=failing_tool,
        slow_trace=slow_trace,
        expensive_trace=expensive_trace,
    )

    root_start = datetime.now(timezone.utc) - timedelta(
        days=random.random() * max(days, 1),
        seconds=random.randint(0, 86400),
    )
    cursor = root_start + timedelta(milliseconds=random.randint(5, 40))
    spans: list[dict[str, Any]] = []
    root_id = span_id()

    retrieval_duration = scaled_duration(ctx, "retrieval", 50, 500)
    retrieval_fails = failed and ctx.failing_span_type == "retrieval"
    retrieval = make_span(
        ctx,
        root_id,
        "retrieval",
        "retrieval",
        cursor,
        retrieval_duration if not retrieval_fails else random.randint(900, 1800),
        tool_name="vector_search",
        fail=retrieval_fails,
    )
    spans.append(retrieval)

    if route == "/rag/answer":
        doc_count = random.randint(3, 6)
    elif route.startswith("/agent"):
        doc_count = random.randint(2, 5)
    else:
        doc_count = random.randint(1, 3)
    doc_start = cursor + timedelta(milliseconds=15)
    for index in range(doc_count):
        spans.append(
            make_span(
                ctx,
                retrieval["span_id"],
                f"document_lookup_{index + 1}",
                "document_lookup",
                doc_start + timedelta(milliseconds=index * random.randint(25, 70)),
                scaled_duration(ctx, "document_lookup", 20, 200),
                tool_name="vector_search",
                tool_args=json.dumps({"top_k": random.choice([3, 5, 8]), "namespace": route.strip("/") or "chat"}),
            )
        )
    cursor = max(span["end_time"].replace(tzinfo=timezone.utc) for span in spans) + timedelta(milliseconds=random.randint(20, 120))

    if route.startswith("/agent"):
        tool_count = random.randint(2, 5)
    elif route == "/chat":
        tool_count = random.randint(0, 2)
    else:
        tool_count = random.randint(0, 1)
    for index in range(tool_count):
        tool = ctx.failing_tool if failed and ctx.failing_span_type == "tool" and index == 0 else random.choice(TOOLS)
        tool_fails = failed and ctx.failing_span_type == "tool" and index == 0
        spans.append(
            make_span(
                ctx,
                root_id,
                f"tool_call.{tool}",
                "tool",
                cursor,
                scaled_duration(ctx, "tool", 100, 2000) if not tool_fails else random.randint(1200, 3500),
                tool_name=tool,
                tool_args=json.dumps({"query": "synthetic task context", "attempt": index + 1}),
                fail=tool_fails,
            )
        )
        cursor = spans[-1]["end_time"].replace(tzinfo=timezone.utc) + timedelta(milliseconds=random.randint(40, 180))

    input_tokens, output_tokens = pick_tokens(route)
    if ctx.expensive_trace:
        input_tokens = int(input_tokens * random.uniform(2.5, 4.5))
        output_tokens = int(output_tokens * random.uniform(2.0, 3.8))
    llm_fails = failed and ctx.failing_span_type == "llm"
    model_duration = int(random.randint(650, 1800) + output_tokens * random.uniform(2.2, 4.8))
    spans.append(
        make_span(
            ctx,
            root_id,
            "model_inference",
            "llm",
            cursor,
            scaled_duration(ctx, "llm", model_duration, model_duration + 1200) if not llm_fails else random.randint(7000, 12000),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            fail=llm_fails,
        )
    )
    cursor = spans[-1]["end_time"].replace(tzinfo=timezone.utc) + timedelta(milliseconds=random.randint(25, 120))

    include_guardrail = random.random() < 0.65 or ctx.failing_span_type == "guardrail"
    if include_guardrail:
        guardrail_fails = failed and ctx.failing_span_type == "guardrail"
        spans.append(
            make_span(
                ctx,
                root_id,
                "guardrail_check",
                "guardrail",
                cursor,
                scaled_duration(ctx, "guardrail", 50, 400),
                fail=guardrail_fails,
            )
        )
        cursor = spans[-1]["end_time"].replace(tzinfo=timezone.utc) + timedelta(milliseconds=random.randint(10, 60))

    response_fails = failed and ctx.failing_span_type == "response"
    spans.append(
        make_span(
            ctx,
            root_id,
            "final_response",
            "response",
            cursor,
            scaled_duration(ctx, "response", 10, 80),
            fail=response_fails,
        )
    )

    root_end = max(span["end_time"].replace(tzinfo=timezone.utc) for span in spans) + timedelta(milliseconds=random.randint(5, 25))
    root_status = "ERROR" if failed else "OK"
    root_error_type = ctx.failure_type or ""
    root_error_message = error_message(root_error_type, ctx.failing_tool, ctx.model) if root_error_type else ""
    root = {
        "trace_id": ctx.trace_id,
        "span_id": root_id,
        "parent_span_id": "",
        "name": f"{ctx.route} request",
        "kind": "SERVER",
        "service_name": service_for("request"),
        "start_time": root_start.replace(tzinfo=None),
        "end_time": root_end.replace(tzinfo=None),
        "duration_ms": round((root_end - root_start).total_seconds() * 1000, 3),
        "status_code": root_status,
        "status_message": root_error_message,
        "span_type": "request",
        "gen_ai_system": "synthetic",
        "gen_ai_request_model": ctx.model,
        "gen_ai_response_model": "",
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "estimated_cost_usd": 0.0,
        "route": ctx.route,
        "user_id": ctx.user_id,
        "session_id": ctx.session_id,
        "prompt_template": ctx.prompt_template,
        "tool_name": "",
        "tool_args": "",
        "error_type": root_error_type,
        "error_message": root_error_message,
        "attributes": json.dumps(
            {
                "app.route": ctx.route,
                "app.user_id": ctx.user_id,
                "app.session_id": ctx.session_id,
                "app.prompt_template": ctx.prompt_template,
                "synthetic": True,
                "failure.injected": failed,
                "slow_trace": slow_trace,
                "expensive_trace": expensive_trace,
            },
            separators=(",", ":"),
        ),
        "is_demo": 1,
    }
    return [root, *spans], failed, slow_trace


def insert_spans(client: Any, database: str, rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    client.insert(f"{database}.spans", [[row[column] for column in COLUMNS] for row in rows], column_names=COLUMNS)
    return len(rows)


def main() -> None:
    args = parse_args()
    if args.seed is not None:
        random.seed(args.seed)
    if args.traces < 1 and not args.target_spans:
        raise SystemExit("--traces must be positive")
    if args.target_spans is not None and args.target_spans < 1:
        raise SystemExit("--target-spans must be positive")
    if not 0 <= args.failure_rate <= 1:
        raise SystemExit("--failure-rate must be between 0 and 1")

    database = validate_identifier(args.database)
    start = time.perf_counter()
    client = connect(args)
    init_schema(client, database)
    if args.reset:
        print("resetting existing demo rows (is_demo = 1)")
        reset_demo_data(client, database)

    pending: list[dict[str, Any]] = []
    inserted_spans = 0
    generated_traces = 0
    failed_traces = 0
    slow_traces = 0
    total_tokens = 0
    total_cost = 0.0
    batches = 0
    estimated_trace_count = max(1, int(args.target_spans / 9)) if args.target_spans else args.traces
    if args.target_spans:
        print(f"target_spans={args.target_spans} estimated_traces={estimated_trace_count} batch_size={args.batch_size}")

    while True:
        if args.target_spans:
            if generated_traces > 0 and inserted_spans + len(pending) >= args.target_spans:
                break
        elif generated_traces >= args.traces:
            break

        rows, failed, slow = generate_trace(args.days, args.failure_rate)
        generated_traces += 1
        pending.extend(rows)
        failed_traces += int(failed)
        slow_traces += int(slow)
        total_tokens += sum(row["total_tokens"] for row in rows)
        total_cost += sum(row["estimated_cost_usd"] for row in rows)

        if len(pending) >= args.batch_size:
            inserted_spans += insert_spans(client, database, pending)
            batches += 1
            pending.clear()
            elapsed = time.perf_counter() - start
            print(f"traces_generated={generated_traces} spans_inserted={inserted_spans} batches={batches} elapsed={elapsed:.1f}s")

    if pending:
        inserted_spans += insert_spans(client, database, pending)
        batches += 1

    elapsed = time.perf_counter() - start
    print("\nSeed complete")
    print(f"traces generated: {generated_traces}")
    print(f"spans generated: {inserted_spans}")
    print(f"failed traces: {failed_traces}")
    print(f"observed failure rate: {failed_traces / generated_traces:.4f}")
    print(f"slow successful traces: {slow_traces}")
    print(f"estimated total tokens: {total_tokens}")
    print(f"estimated total cost: ${total_cost:.4f}")
    print(f"average spans per trace: {inserted_spans / generated_traces:.2f}")
    print(f"batches inserted: {batches}")
    print(f"insert duration: {elapsed:.2f}s")


if __name__ == "__main__":
    main()
