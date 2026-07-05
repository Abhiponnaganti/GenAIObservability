import hashlib
from collections import defaultdict
from typing import Any

from app.db.clickhouse import query_clickhouse


def _label(error_type: str, span_type: str, tool: str, model: str, route: str) -> str:
    if error_type == "retrieval_timeout":
        return "Vector search retrieval timeouts"
    if error_type == "malformed_tool_args" and tool == "sql_query":
        return "SQL tool malformed arguments"
    if error_type == "malformed_tool_args":
        return f"{tool or 'Tool'} malformed arguments"
    if error_type == "tool_unavailable":
        return f"{tool or 'Tool'} unavailable"
    if error_type == "rate_limit":
        return "Model inference rate limits"
    if error_type == "model_timeout":
        return "Model inference timeouts"
    if error_type == "guardrail_rejection":
        return f"Guardrail rejections on {route or 'unknown'} route"
    if error_type == "hallucination_flag":
        return "Unsupported answer flags"
    return f"{span_type or 'span'} failures on {route or 'unknown'}"


def _hint(error_type: str, tool: str, model: str, route: str) -> str:
    if error_type == "retrieval_timeout":
        return "Check vector index latency, query fanout, and retrieval timeout budgets."
    if error_type == "malformed_tool_args":
        return f"Inspect argument schema validation before calling {tool or 'the tool'}."
    if error_type == "tool_unavailable":
        return f"Check dependency health and retry behavior for {tool or 'external tools'}."
    if error_type == "rate_limit":
        return f"Review model-gateway concurrency and provider quota for {model or 'the model'}."
    if error_type == "model_timeout":
        return "Compare output token counts against model timeout settings."
    if error_type == "guardrail_rejection":
        return f"Review prompt template and policy thresholds for {route or 'this route'}."
    if error_type == "hallucination_flag":
        return "Inspect retrieval coverage and answer citation checks."
    return "Open the example traces and compare the failed span attributes."


def _cluster_id(signature: tuple[str, ...]) -> str:
    signature_text = "|".join(signature)
    return hashlib.sha1(signature_text.encode("utf-8")).hexdigest()[:12]


def failure_clusters(limit: int = 20) -> list[dict[str, Any]]:
    capped_limit = max(1, min(limit, 100))
    query = """
        WITH failed_trace_ids AS (
            SELECT trace_id
            FROM spans
            GROUP BY trace_id
            HAVING countIf(status_code = 'ERROR') > 0
        )
        SELECT
            trace_id,
            anyIf(error_type, status_code = 'ERROR' AND error_type != '') AS error_type,
            anyIf(span_type, status_code = 'ERROR') AS failing_span_type,
            anyIf(tool_name, status_code = 'ERROR' AND tool_name != '') AS tool_name,
            anyIf(gen_ai_request_model, gen_ai_request_model != '') AS model,
            anyIf(route, route != '') AS route,
            arrayStringConcat(
                arrayMap(item -> item.2, arraySlice(arraySort(groupArray((start_time, span_type))), 1, 8)),
                ' > '
            ) AS rough_span_sequence
        FROM spans
        WHERE trace_id IN (SELECT trace_id FROM failed_trace_ids)
        GROUP BY trace_id
        LIMIT 20000
    """
    result = query_clickhouse(query)
    rows = [dict(zip(result.column_names, row, strict=False)) for row in result.result_rows]
    total_failed = max(len(rows), 1)

    traces_by_signature: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        signature = (
            row.get("error_type") or "unknown",
            row.get("failing_span_type") or "unknown",
            row.get("tool_name") or "",
            row.get("model") or "",
            row.get("route") or "",
            row.get("rough_span_sequence") or "",
        )
        traces_by_signature[signature].append(row)

    clusters: list[dict[str, Any]] = []
    for signature, members in traces_by_signature.items():
        error_type, span_type, tool, model, route, sequence = signature
        count = len(members)
        clusters.append(
            {
                "cluster_id": _cluster_id(signature),
                "label": _label(error_type, span_type, tool, model, route),
                "count": count,
                "percentage": round(count / total_failed * 100, 2),
                "error_type": error_type,
                "affected_route": route or "unknown",
                "affected_tool": tool or "none",
                "affected_model": model or "unknown",
                "rough_span_sequence": sequence,
                "example_trace_ids": [member["trace_id"] for member in members[:5]],
                "common_failure_summary": f"{count} failed trace(s) with {error_type} on {span_type}.",
                "suggested_debug_hint": _hint(error_type, tool, model, route),
            }
        )

    return sorted(clusters, key=lambda item: (-item["count"], item["label"]))[:capped_limit]
