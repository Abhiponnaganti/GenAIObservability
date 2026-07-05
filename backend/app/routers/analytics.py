from fastapi import APIRouter

from app.models.api_models import CostPoint, ErrorPoint, LatencyPoint
from app.services.analytics_service import cost, errors, latency

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/latency", response_model=list[LatencyPoint])
def latency_breakdown(group_by: str = "span_type") -> list[LatencyPoint]:
    return latency(group_by)


@router.get("/cost", response_model=list[CostPoint])
def cost_breakdown(group_by: str = "gen_ai_request_model") -> list[CostPoint]:
    return cost(group_by)


@router.get("/errors", response_model=list[ErrorPoint])
def error_breakdown(group_by: str = "error_type") -> list[ErrorPoint]:
    return errors(group_by)
