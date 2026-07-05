from __future__ import annotations

import random
from dataclasses import dataclass


FAILURE_TYPES = [
    "retrieval_timeout",
    "malformed_tool_args",
    "tool_unavailable",
    "rate_limit",
    "model_timeout",
    "guardrail_rejection",
    "hallucination_flag",
]


@dataclass(frozen=True)
class InjectedFailure:
    error_type: str
    span_type: str
    tool_name: str = ""

    @property
    def message(self) -> str:
        if self.error_type == "retrieval_timeout":
            return "Vector retrieval exceeded the configured timeout."
        if self.error_type == "malformed_tool_args":
            return f"Tool arguments failed validation for {self.tool_name}."
        if self.error_type == "tool_unavailable":
            return f"{self.tool_name} is temporarily unavailable."
        if self.error_type == "rate_limit":
            return "Model provider returned a rate limit response."
        if self.error_type == "model_timeout":
            return "Model inference exceeded the request deadline."
        if self.error_type == "guardrail_rejection":
            return "Guardrail rejected the generated answer."
        return "Response checker flagged unsupported claims."


def maybe_failure(failure_rate: float) -> InjectedFailure | None:
    if random.random() >= failure_rate:
        return None

    error_type = random.choice(FAILURE_TYPES)
    if error_type == "retrieval_timeout":
        return InjectedFailure(error_type, "retrieval", "vector_search")
    if error_type in {"malformed_tool_args", "tool_unavailable"}:
        return InjectedFailure(error_type, "tool", random.choice(["sql_query", "calculator", "web_search"]))
    if error_type in {"rate_limit", "model_timeout"}:
        return InjectedFailure(error_type, "llm")
    if error_type == "guardrail_rejection":
        return InjectedFailure(error_type, "guardrail")
    return InjectedFailure(error_type, "response")
