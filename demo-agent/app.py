from __future__ import annotations

import json
import random
import time
import uuid
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from failure_injector import InjectedFailure, maybe_failure
from instrumentation import configure_tracing, get_tracer


ROUTES = ["/chat", "/rag/answer", "/agent/research", "/agent/support", "/summarize"]
MODELS = ["gpt-4o-mini", "gpt-4.1-mini", "claude-3-5-haiku", "llama-3.1-8b", "mistral-small"]
PROMPT_TEMPLATES = ["customer_support_v2", "rag_answer_default", "research_agent_v1", "summarizer_short", "code_assistant_v3"]
TOOLS = ["web_search", "sql_query", "calculator", "ticket_lookup", "refund_policy_lookup"]


@contextmanager
def span_with_failure(name: str, span_type: str, failure: InjectedFailure | None, **attrs):
    tracer = get_tracer()
    should_fail = failure is not None and failure.span_type == span_type
    with tracer.start_as_current_span(name) as span:
        span.set_attribute("span_type", span_type)
        for key, value in attrs.items():
            if value is not None:
                span.set_attribute(key, value)
        if should_fail:
            span.set_attribute("error_type", failure.error_type)
            span.set_attribute("error_message", failure.message)
            span.set_status(Status(StatusCode.ERROR, failure.message))
        yield span, should_fail


def sleep_ms(low: int, high: int) -> None:
    time.sleep(random.randint(low, high) / 1000)


def token_range(route: str) -> tuple[int, int]:
    if route in {"/rag/answer", "/summarize"}:
        return random.randint(1000, 5000), random.randint(300, 1200)
    if route.startswith("/agent"):
        return random.randint(2000, 8000), random.randint(500, 2000)
    return random.randint(200, 900), random.randint(100, 500)


def run_request(failure_rate: float = 0.08) -> None:
    route = random.choice(ROUTES)
    model = random.choice(MODELS)
    prompt_template = random.choice(PROMPT_TEMPLATES)
    user_id = f"user_{random.randint(1, 250):03d}"
    session_id = f"sess_{uuid.uuid4().hex[:10]}"
    failure = maybe_failure(failure_rate)

    root_attrs = {
        "app.route": route,
        "app.user_id": user_id,
        "app.session_id": session_id,
        "app.prompt_template": prompt_template,
        "gen_ai.system": "synthetic",
        "gen_ai.request.model": model,
    }
    with span_with_failure(f"{route} request", "request", failure, **root_attrs) as (root_span, _):
        with span_with_failure("retrieval", "retrieval", failure, tool_name="vector_search", **root_attrs) as (_, failed):
            sleep_ms(900, 1600) if failed else sleep_ms(50, 500)
            for index in range(random.randint(1, 3)):
                with span_with_failure(
                    f"document_lookup_{index + 1}",
                    "document_lookup",
                    None,
                    tool_name="vector_search",
                    tool_args=json.dumps({"top_k": 5}),
                    **root_attrs,
                ):
                    sleep_ms(20, 200)

        for index in range(random.randint(0, 3)):
            tool = failure.tool_name if failure and failure.span_type == "tool" and index == 0 else random.choice(TOOLS)
            with span_with_failure(
                f"tool_call.{tool}",
                "tool",
                failure if index == 0 else None,
                tool_name=tool,
                tool_args=json.dumps({"query": "synthetic task context"}),
                **root_attrs,
            ) as (_, failed):
                sleep_ms(1200, 2500) if failed else sleep_ms(100, 2000)

        input_tokens, output_tokens = token_range(route)
        with span_with_failure(
            "model_inference",
            "llm",
            failure,
            **{
                **root_attrs,
                "gen_ai.response.model": model,
                "gen_ai.usage.input_tokens": input_tokens,
                "gen_ai.usage.output_tokens": output_tokens,
                "gen_ai.operation.name": "chat",
                "gen_ai.prompt": "synthetic prompt",
                "gen_ai.completion": "synthetic completion",
            },
        ) as (_, failed):
            sleep_ms(7000, 12000) if failed else sleep_ms(800, 8000)

        if random.random() < 0.65 or (failure and failure.span_type == "guardrail"):
            with span_with_failure("guardrail_check", "guardrail", failure, **root_attrs):
                sleep_ms(50, 400)

        with span_with_failure("final_response", "response", failure, **root_attrs):
            sleep_ms(10, 80)

        if failure:
            root_span.set_attribute("error_type", failure.error_type)
            root_span.set_attribute("error_message", failure.message)
            root_span.set_status(Status(StatusCode.ERROR, failure.message))


if __name__ == "__main__":
    configure_tracing()
    run_request(float(__import__("os").getenv("FAILURE_RATE", "0.08")))
