import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.requests import Request

from app.config import get_settings
from app.db.clickhouse import ClickHouseQueryError, clickhouse_ping, init_schema, table_ready, wait_for_clickhouse
from app.routers import analytics, clusters, stats, traces

settings = get_settings()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="GenAI Observability Platform",
    description="Trace analytics APIs backed by ClickHouse.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ClickHouseQueryError)
def clickhouse_query_exception_handler(request: Request, exc: ClickHouseQueryError) -> JSONResponse:
    logger.exception("ClickHouse query failed for %s", request.url.path)
    return JSONResponse(
        status_code=503,
        content={
            "detail": "ClickHouse query failed",
            "path": request.url.path,
            "hint": "Check ClickHouse health, credentials, and seeded demo data.",
        },
    )


@app.on_event("startup")
def startup() -> None:
    if not wait_for_clickhouse(timeout_seconds=60):
        logger.warning("ClickHouse was not reachable during startup; health will report degraded.")
        return
    try:
        init_schema()
    except Exception:
        logger.exception("ClickHouse schema initialization failed.")


@app.get("/health")
def health() -> dict[str, object]:
    clickhouse_ok = clickhouse_ping()
    spans_table_ready = table_ready() if clickhouse_ok else False
    return {
        "status": "ok" if clickhouse_ok and spans_table_ready else "degraded",
        "clickhouse": clickhouse_ok,
        "database": settings.clickhouse_database,
        "spans_table_ready": spans_table_ready,
    }


app.include_router(traces.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(clusters.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
