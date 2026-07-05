from fastapi import APIRouter

from app.models.api_models import StatsSummary
from app.services.stats_service import summary

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/summary", response_model=StatsSummary)
def stats_summary() -> StatsSummary:
    return summary()
