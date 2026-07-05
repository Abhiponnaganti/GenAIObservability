from typing import Any

from pydantic import BaseModel, Field


class TraceListItem(BaseModel):
    trace_id: str
    root_span_name: str
    start_time: str
    duration_ms: float
    status: str
    span_count: int
    model: str
    route: str
    user_id: str
    session_id: str
    total_tokens: int
    estimated_cost_usd: float
    error_type: str


class SpanNode(BaseModel):
    trace_id: str
    span_id: str
    parent_span_id: str
    name: str
    kind: str
    service_name: str
    start_time: str
    end_time: str
    duration_ms: float
    relative_start_ms: float
    relative_end_ms: float
    depth: int
    has_missing_parent: bool
    status_code: str
    status_message: str
    span_type: str
    gen_ai_system: str
    gen_ai_request_model: str
    gen_ai_response_model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    route: str
    user_id: str
    session_id: str
    prompt_template: str
    tool_name: str
    tool_args: str
    error_type: str
    error_message: str
    attributes: dict[str, Any]
    children: list["SpanNode"] = Field(default_factory=list)


class TraceSummary(BaseModel):
    trace_id: str
    root_span_name: str
    trace_start_time: str
    trace_end_time: str
    total_duration_ms: float
    start_time: str
    end_time: str
    duration_ms: float
    span_count: int
    failed_span_count: int
    max_depth: int
    critical_path_duration_ms: float
    status: str
    model: str
    route: str
    user_id: str
    session_id: str
    total_tokens: int
    estimated_cost_usd: float
    error_type: str


class TraceDetail(BaseModel):
    summary: TraceSummary
    spans: list[SpanNode]
    span_tree: list[SpanNode]


class LatencyPoint(BaseModel):
    group: str
    count: int
    p50_ms: float
    p95_ms: float
    p99_ms: float
    avg_ms: float
    max_ms: float


class CostPoint(BaseModel):
    group: str
    trace_count: int
    total_tokens: int
    total_input_tokens: int
    total_output_tokens: int
    estimated_cost_usd: float


class ErrorPoint(BaseModel):
    group: str
    error_count: int
    affected_traces: int
    percentage_of_failures: float
    example_trace_id: str


class FailureCluster(BaseModel):
    cluster_id: str
    label: str
    count: int
    percentage: float
    error_type: str
    affected_route: str
    affected_tool: str
    affected_model: str
    rough_span_sequence: str
    example_trace_ids: list[str]
    common_failure_summary: str
    suggested_debug_hint: str


class StatsSummary(BaseModel):
    total_traces: int
    total_spans: int
    failed_traces: int
    error_rate: float
    total_tokens: int
    estimated_cost_usd: float
    p95_trace_duration_ms: float
    models_count: int
    routes_count: int
