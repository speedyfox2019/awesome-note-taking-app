"""Keep the backend container up after applying the Plan B schema.

REST routes are not implemented in this phase. The process waits for Postgres,
creates the schema, then idles so `docker compose exec backend pytest` can run.
"""

from __future__ import annotations

import time

from sqlalchemy.exc import OperationalError

from app.db import get_engine, ping
from app.migrations import apply_schema


def wait_for_database(attempts: int = 30, delay_seconds: float = 1.0) -> None:
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            ping()
            return
        except OperationalError as exc:
            last_error = exc
            time.sleep(delay_seconds)
    raise RuntimeError("Postgres did not become reachable") from last_error


def main() -> None:
    wait_for_database()
    apply_schema(get_engine())
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
