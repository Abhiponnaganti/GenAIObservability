import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import clickhouse_connect
from clickhouse_connect.driver.exceptions import ClickHouseError
from clickhouse_connect.driver.client import Client

from app.config import get_settings


class ClickHouseQueryError(RuntimeError):
    """Raised when ClickHouse rejects or fails a query."""


def _create_client(database: str | None = None) -> Client:
    settings = get_settings()
    kwargs: dict[str, Any] = dict(
        host=settings.clickhouse_host,
        port=settings.clickhouse_port,
        username=settings.clickhouse_user,
        password=settings.clickhouse_password,
        connect_timeout=5,
        send_receive_timeout=30,
    )
    if database:
        kwargs["database"] = database
    return clickhouse_connect.get_client(**kwargs)


@contextmanager
def clickhouse_client(database: str | None = "__default__") -> Iterator[Client]:
    settings = get_settings()
    resolved_database = settings.clickhouse_database if database == "__default__" else database
    client = _create_client(resolved_database)
    try:
        yield client
    except ClickHouseError as exc:
        raise ClickHouseQueryError(str(exc)) from exc
    finally:
        close = getattr(client, "close", None)
        if callable(close):
            close()


def query_clickhouse(query: str, parameters: dict[str, Any] | None = None):
    with clickhouse_client() as client:
        return client.query(query, parameters=parameters)


def clickhouse_ping() -> bool:
    try:
        return bool(_create_client().ping())
    except Exception:
        return False


def table_ready() -> bool:
    settings = get_settings()
    try:
        result = query_clickhouse(
            """
            SELECT count()
            FROM system.tables
            WHERE database = {database:String}
              AND name = 'spans'
            """,
            parameters={"database": settings.clickhouse_database},
        )
        return bool(result.result_rows and result.result_rows[0][0] == 1)
    except Exception:
        return False


def wait_for_clickhouse(timeout_seconds: int = 60, interval_seconds: float = 2.0) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if clickhouse_ping():
            return True
        time.sleep(interval_seconds)
    return False


def init_schema() -> None:
    settings = get_settings()
    schema_path = Path(__file__).with_name("schema.sql")
    sql = schema_path.read_text(encoding="utf-8").replace("genai_observability", settings.clickhouse_database)
    with clickhouse_client(database=None) as admin_client:
        for statement in sql.split(";"):
            cleaned = statement.strip()
            if cleaned:
                admin_client.command(cleaned)
