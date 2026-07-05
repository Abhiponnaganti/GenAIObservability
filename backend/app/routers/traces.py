from fastapi import APIRouter, HTTPException, Query

from app.models.api_models import TraceDetail, TraceListItem
from app.services.trace_service import get_trace_detail, list_traces

router = APIRouter(prefix="/traces", tags=["traces"])


@router.get("", response_model=list[TraceListItem])
def recent_traces(
    limit: int = Query(100, ge=1, le=1000),
    status: str | None = None,
    model: str | None = None,
    route: str | None = None,
    error_type: str | None = None,
    user_id: str | None = None,
    session_id: str | None = None,
    sort_by: str = "start_time",
    sort_order: str = "desc",
) -> list[TraceListItem]:
    return list_traces(
        limit=limit,
        status=status,
        model=model,
        route=route,
        error_type=error_type,
        user_id=user_id,
        session_id=session_id,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/{trace_id}", response_model=TraceDetail)
def trace_detail(trace_id: str) -> TraceDetail:
    trace = get_trace_detail(trace_id)
    if trace is None:
        raise HTTPException(status_code=404, detail="Trace not found")
    return trace
