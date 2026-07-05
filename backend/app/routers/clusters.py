from fastapi import APIRouter, Query

from app.models.api_models import FailureCluster
from app.services.clustering_service import failure_clusters

router = APIRouter(prefix="/clusters", tags=["clusters"])


@router.get("/failures", response_model=list[FailureCluster])
def recurring_failures(limit: int = Query(20, ge=1, le=100)) -> list[FailureCluster]:
    return failure_clusters(limit)
