export type TraceListItem = {
  trace_id: string;
  root_span_name: string;
  start_time: string;
  duration_ms: number;
  status: string;
  span_count: number;
  model: string;
  route: string;
  user_id: string;
  session_id: string;
  total_tokens: number;
  estimated_cost_usd: number;
  error_type: string;
};

export type SpanNode = {
  trace_id: string;
  span_id: string;
  parent_span_id: string;
  name: string;
  kind: string;
  service_name: string;
  start_time: string;
  end_time: string;
  duration_ms: number;
  relative_start_ms: number;
  relative_end_ms: number;
  depth: number;
  has_missing_parent: boolean;
  status_code: string;
  status_message: string;
  span_type: string;
  gen_ai_system: string;
  gen_ai_request_model: string;
  gen_ai_response_model: string;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number;
  route: string;
  user_id: string;
  session_id: string;
  prompt_template: string;
  tool_name: string;
  tool_args: string;
  error_type: string;
  error_message: string;
  attributes: Record<string, unknown>;
  children: SpanNode[];
};

export type TraceSummary = {
  trace_id: string;
  root_span_name: string;
  trace_start_time: string;
  trace_end_time: string;
  total_duration_ms: number;
  start_time: string;
  end_time: string;
  duration_ms: number;
  span_count: number;
  failed_span_count: number;
  max_depth: number;
  critical_path_duration_ms: number;
  status: string;
  model: string;
  route: string;
  user_id: string;
  session_id: string;
  total_tokens: number;
  estimated_cost_usd: number;
  error_type: string;
};

export type TraceDetail = {
  summary: TraceSummary;
  spans: SpanNode[];
  span_tree: SpanNode[];
};

export type LatencyPoint = {
  group: string;
  count: number;
  p50_ms: number;
  p95_ms: number;
  p99_ms: number;
  avg_ms: number;
  max_ms: number;
};

export type CostPoint = {
  group: string;
  trace_count: number;
  total_tokens: number;
  total_input_tokens: number;
  total_output_tokens: number;
  estimated_cost_usd: number;
};

export type ErrorPoint = {
  group: string;
  error_count: number;
  affected_traces: number;
  percentage_of_failures: number;
  example_trace_id: string;
};

export type FailureCluster = {
  cluster_id: string;
  label: string;
  count: number;
  percentage: number;
  error_type: string;
  affected_route: string;
  affected_tool: string;
  affected_model: string;
  rough_span_sequence: string;
  example_trace_ids: string[];
  common_failure_summary: string;
  suggested_debug_hint: string;
};

export type StatsSummary = {
  total_traces: number;
  total_spans: number;
  failed_traces: number;
  error_rate: number;
  total_tokens: number;
  estimated_cost_usd: number;
  p95_trace_duration_ms: number;
  models_count: number;
  routes_count: number;
};

export type HealthStatus = {
  status: string;
  clickhouse: boolean;
  database: string;
  spans_table_ready: boolean;
};
