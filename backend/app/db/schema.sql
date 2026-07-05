CREATE DATABASE IF NOT EXISTS genai_observability;

CREATE TABLE IF NOT EXISTS genai_observability.spans
(
    trace_id String,
    span_id String,
    parent_span_id String,
    name String,
    kind String,
    service_name String,
    start_time DateTime64(3),
    end_time DateTime64(3),
    duration_ms Float64,
    status_code String,
    status_message String,
    span_type String,
    gen_ai_system String,
    gen_ai_request_model String,
    gen_ai_response_model String,
    input_tokens UInt32,
    output_tokens UInt32,
    total_tokens UInt32,
    estimated_cost_usd Float64,
    route String,
    user_id String,
    session_id String,
    prompt_template String,
    tool_name String,
    tool_args String,
    error_type String,
    error_message String,
    attributes String,
    is_demo UInt8,
    created_at DateTime DEFAULT now()
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(start_time)
ORDER BY (trace_id, start_time, span_id)
TTL created_at + INTERVAL 180 DAY
SETTINGS index_granularity = 8192;
