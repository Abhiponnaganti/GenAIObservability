import json
from datetime import datetime
from typing import Any

from app.db.clickhouse import query_clickhouse


SPAN_COLUMNS = [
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
]


def _stringify_time(value: Any) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _parse_attributes(value: str) -> dict[str, Any]:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, dict) else {"raw": parsed}
    except json.JSONDecodeError:
        return {"raw": value, "parse_error": "malformed_json"}


def _row_to_span(row: dict[str, Any], trace_start: datetime) -> dict[str, Any]:
    start_time = row["start_time"]
    end_time = row["end_time"]
    relative_start_ms = 0.0
    relative_end_ms = float(row["duration_ms"] or 0)
    if isinstance(start_time, datetime) and isinstance(end_time, datetime) and isinstance(trace_start, datetime):
        relative_start_ms = (start_time - trace_start).total_seconds() * 1000
        relative_end_ms = (end_time - trace_start).total_seconds() * 1000

    return {
        **row,
        "start_time": _stringify_time(row["start_time"]),
        "end_time": _stringify_time(row["end_time"]),
        "relative_start_ms": round(relative_start_ms, 3),
        "relative_end_ms": round(relative_end_ms, 3),
        "depth": 0,
        "has_missing_parent": False,
        "duration_ms": float(row["duration_ms"] or 0),
        "input_tokens": int(row["input_tokens"] or 0),
        "output_tokens": int(row["output_tokens"] or 0),
        "total_tokens": int(row["total_tokens"] or 0),
        "estimated_cost_usd": float(row["estimated_cost_usd"] or 0),
        "attributes": _parse_attributes(row.get("attributes", "")),
        "children": [],
    }


def _build_tree(spans: list[dict[str, Any]]) -> list[dict[str, Any]]:
    spans_by_id = {span["span_id"]: span for span in spans}
    roots: list[dict[str, Any]] = []
    for span in spans:
        parent_id = span.get("parent_span_id") or ""
        parent = spans_by_id.get(parent_id)
        if parent and parent is not span:
            parent["children"].append(span)
        else:
            span["has_missing_parent"] = bool(parent_id)
            roots.append(span)
    for root in roots:
        _assign_depth(root, 0)
    return roots


def _assign_depth(span: dict[str, Any], depth: int) -> None:
    span["depth"] = depth
    span["children"].sort(key=lambda item: (item["relative_start_ms"], item["span_id"]))
    for child in span["children"]:
        _assign_depth(child, depth + 1)


def _critical_path_duration(span: dict[str, Any]) -> float:
    if not span["children"]:
        return float(span["duration_ms"])
    child_path = max((_critical_path_duration(child) for child in span["children"]), default=0.0)
    if span["span_type"] == "request":
        return max(float(span["duration_ms"]), child_path)
    return max(float(span["duration_ms"]), child_path + float(span["duration_ms"]))


def list_traces(
    limit: int = 100,
    status: str | None = None,
    model: str | None = None,
    route: str | None = None,
    error_type: str | None = None,
    user_id: str | None = None,
    session_id: str | None = None,
    sort_by: str = "start_time",
    sort_order: str = "desc",
) -> list[dict[str, Any]]:
    where_clauses = ["1 = 1"]
    params: dict[str, Any] = {"limit": max(1, min(limit, 1000))}

    if status:
        where_clauses.append("trace_status = {status:String}")
        params["status"] = status
    if model:
        where_clauses.append("model = {model:String}")
        params["model"] = model
    if route:
        where_clauses.append("route = {route:String}")
        params["route"] = route
    if error_type:
        where_clauses.append("error_type = {error_type:String}")
        params["error_type"] = error_type
    if user_id:
        where_clauses.append("user_id = {user_id:String}")
        params["user_id"] = user_id
    if session_id:
        where_clauses.append("session_id = {session_id:String}")
        params["session_id"] = session_id

    sort_columns = {
        "start_time": "trace_start",
        "duration": "duration_ms",
        "tokens": "total_tokens",
        "cost": "estimated_cost_usd",
    }
    order_column = sort_columns.get(sort_by, "trace_start")
    order_direction = "ASC" if sort_order.lower() == "asc" else "DESC"

    query = f"""
        WITH trace_rollups AS (
            SELECT
                trace_id,
                argMin(name, start_time) AS root_span_name,
                min(start_time) AS trace_start,
                max(end_time) AS trace_end,
                if(countIf(status_code = 'ERROR') > 0, 'ERROR', 'OK') AS trace_status,
                count() AS span_count,
                anyIf(gen_ai_request_model, gen_ai_request_model != '') AS model,
                anyIf(route, route != '') AS route,
                anyIf(user_id, user_id != '') AS user_id,
                anyIf(session_id, session_id != '') AS session_id,
                sumIf(total_tokens, span_type = 'llm') AS total_tokens,
                sumIf(estimated_cost_usd, span_type = 'llm') AS estimated_cost_usd,
                anyIf(error_type, error_type != '') AS error_type
            FROM spans
            GROUP BY trace_id
        )
        SELECT
            trace_id,
            root_span_name,
            toString(trace_start) AS start_time,
            dateDiff('millisecond', trace_start, trace_end) AS duration_ms,
            trace_status AS status,
            span_count,
            model,
            route,
            user_id,
            session_id,
            total_tokens,
            estimated_cost_usd,
            error_type
        FROM trace_rollups
        WHERE {' AND '.join(where_clauses)}
        ORDER BY {order_column} {order_direction}
        LIMIT {{limit:UInt32}}
    """
    result = query_clickhouse(query, parameters=params)
    return [dict(zip(result.column_names, row, strict=False)) for row in result.result_rows]


def get_trace_detail(trace_id: str) -> dict[str, Any] | None:
    query = f"""
        SELECT {", ".join(SPAN_COLUMNS)}
        FROM spans
        WHERE trace_id = {{trace_id:String}}
        ORDER BY start_time ASC, span_id ASC
    """
    result = query_clickhouse(query, parameters={"trace_id": trace_id})
    if not result.result_rows:
        return None

    raw_rows = [dict(zip(result.column_names, row, strict=False)) for row in result.result_rows]
    trace_start = min(row["start_time"] for row in raw_rows)
    trace_end = max(row["end_time"] for row in raw_rows)
    spans = [_row_to_span(row, trace_start) for row in raw_rows]
    span_tree = _build_tree(spans)
    root_candidates = [span for span in span_tree if not span["has_missing_parent"]]
    root = root_candidates[0] if root_candidates else span_tree[0] if span_tree else spans[0]
    failed_span_count = sum(1 for span in spans if span["status_code"] == "ERROR")
    max_depth = max((span["depth"] for span in spans), default=0)
    critical_path_duration_ms = max((_critical_path_duration(root_span) for root_span in span_tree), default=0.0)
    total_tokens = sum(span["total_tokens"] for span in spans if span["span_type"] == "llm")
    estimated_cost = sum(span["estimated_cost_usd"] for span in spans if span["span_type"] == "llm")
    total_duration_ms = round((trace_end - trace_start).total_seconds() * 1000, 3)

    summary = {
        "trace_id": trace_id,
        "root_span_name": root["name"],
        "trace_start_time": _stringify_time(trace_start),
        "trace_end_time": _stringify_time(trace_end),
        "total_duration_ms": total_duration_ms,
        "start_time": _stringify_time(trace_start),
        "end_time": _stringify_time(trace_end),
        "duration_ms": total_duration_ms,
        "span_count": len(spans),
        "failed_span_count": failed_span_count,
        "max_depth": max_depth,
        "critical_path_duration_ms": round(critical_path_duration_ms, 3),
        "status": "ERROR" if failed_span_count else "OK",
        "model": next((span["gen_ai_request_model"] for span in spans if span["gen_ai_request_model"]), ""),
        "route": next((span["route"] for span in spans if span["route"]), ""),
        "user_id": next((span["user_id"] for span in spans if span["user_id"]), ""),
        "session_id": next((span["session_id"] for span in spans if span["session_id"]), ""),
        "total_tokens": total_tokens,
        "estimated_cost_usd": round(estimated_cost, 6),
        "error_type": next((span["error_type"] for span in spans if span["error_type"]), ""),
    }

    return {"summary": summary, "spans": spans, "span_tree": span_tree}
