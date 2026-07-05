from typing import Any

from app.db.clickhouse import query_clickhouse


LATENCY_GROUPS = {
    "span_type": "span_type",
    "gen_ai_request_model": "gen_ai_request_model",
    "model": "gen_ai_request_model",
    "route": "route",
    "tool_name": "tool_name",
}

COST_GROUPS = {
    "gen_ai_request_model": "gen_ai_request_model",
    "model": "gen_ai_request_model",
    "route": "route",
    "prompt_template": "prompt_template",
    "user_id": "user_id",
    "day": "toString(toDate(start_time))",
}

ERROR_GROUPS = {
    "error_type": "error_type",
    "tool_name": "tool_name",
    "route": "route",
    "gen_ai_request_model": "gen_ai_request_model",
    "model": "gen_ai_request_model",
}


def latency(group_by: str = "span_type") -> list[dict[str, Any]]:
    group_expr = LATENCY_GROUPS.get(group_by, LATENCY_GROUPS["span_type"])
    query = f"""
        SELECT
            if({group_expr} = '', 'unknown', {group_expr}) AS group,
            count() AS count,
            quantile(0.50)(duration_ms) AS p50_ms,
            quantile(0.95)(duration_ms) AS p95_ms,
            quantile(0.99)(duration_ms) AS p99_ms,
            avg(duration_ms) AS avg_ms,
            max(duration_ms) AS max_ms
        FROM spans
        WHERE duration_ms > 0
        GROUP BY group
        ORDER BY p95_ms DESC
        LIMIT 50
    """
    result = query_clickhouse(query)
    return [dict(zip(result.column_names, row, strict=False)) for row in result.result_rows]


def cost(group_by: str = "gen_ai_request_model") -> list[dict[str, Any]]:
    group_expr = COST_GROUPS.get(group_by, COST_GROUPS["gen_ai_request_model"])
    query = f"""
        SELECT
            if({group_expr} = '', 'unknown', {group_expr}) AS group,
            uniqExact(trace_id) AS trace_count,
            sum(total_tokens) AS total_tokens,
            sum(input_tokens) AS total_input_tokens,
            sum(output_tokens) AS total_output_tokens,
            sum(estimated_cost_usd) AS estimated_cost_usd
        FROM spans
        WHERE span_type = 'llm'
        GROUP BY group
        ORDER BY estimated_cost_usd DESC
        LIMIT 50
    """
    result = query_clickhouse(query)
    return [dict(zip(result.column_names, row, strict=False)) for row in result.result_rows]


def errors(group_by: str = "error_type") -> list[dict[str, Any]]:
    group_expr = ERROR_GROUPS.get(group_by, ERROR_GROUPS["error_type"])
    query = f"""
        WITH totals AS (
            SELECT uniqExact(trace_id) AS total_failed_traces
            FROM spans
            WHERE status_code = 'ERROR'
        )
        SELECT
            if({group_expr} = '', 'unknown', {group_expr}) AS group,
            count() AS error_count,
            uniqExact(trace_id) AS affected_traces,
            round(affected_traces / nullIf((SELECT total_failed_traces FROM totals), 0) * 100, 2) AS percentage_of_failures,
            any(trace_id) AS example_trace_id
        FROM spans
        WHERE status_code = 'ERROR'
        GROUP BY group
        ORDER BY affected_traces DESC, error_count DESC
        LIMIT 50
    """
    result = query_clickhouse(query)
    return [dict(zip(result.column_names, row, strict=False)) for row in result.result_rows]
