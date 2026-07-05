from typing import Any

from app.db.clickhouse import query_clickhouse


def summary() -> dict[str, Any]:
    query = """
        WITH trace_rollups AS (
            SELECT
                trace_id,
                min(start_time) AS trace_start,
                max(end_time) AS trace_end,
                countIf(status_code = 'ERROR') > 0 AS trace_failed
            FROM spans
            GROUP BY trace_id
        )
        SELECT
            (SELECT count() FROM trace_rollups) AS total_traces,
            count() AS total_spans,
            (SELECT countIf(trace_failed) FROM trace_rollups) AS failed_traces,
            sumIf(total_tokens, span_type = 'llm') AS total_tokens,
            sumIf(estimated_cost_usd, span_type = 'llm') AS estimated_cost_usd,
            (SELECT quantile(0.95)(dateDiff('millisecond', trace_start, trace_end)) FROM trace_rollups) AS p95_trace_duration_ms,
            uniqExactIf(gen_ai_request_model, gen_ai_request_model != '') AS models_count,
            uniqExactIf(route, route != '') AS routes_count
        FROM spans
    """
    result = query_clickhouse(query)
    row = dict(zip(result.column_names, result.result_rows[0], strict=False))
    total_traces = int(row["total_traces"] or 0)
    failed_traces = int(row["failed_traces"] or 0)
    return {
        "total_traces": total_traces,
        "total_spans": int(row["total_spans"] or 0),
        "failed_traces": failed_traces,
        "error_rate": round(failed_traces / total_traces * 100, 2) if total_traces else 0.0,
        "total_tokens": int(row["total_tokens"] or 0),
        "estimated_cost_usd": float(row["estimated_cost_usd"] or 0),
        "p95_trace_duration_ms": float(row["p95_trace_duration_ms"] or 0),
        "models_count": int(row["models_count"] or 0),
        "routes_count": int(row["routes_count"] or 0),
    }
