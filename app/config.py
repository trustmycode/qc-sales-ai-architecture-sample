from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str = "sqlite+aiosqlite:///./architecture-sample.db"
    queue_max_attempts: int = 3
    retry_base_seconds: int = 5
    stale_after_seconds: int = 120
    worker_poll_seconds: float = 1.0

    @classmethod
    def from_environment(cls) -> Settings:
        return cls(
            database_url=os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./architecture-sample.db"),
            queue_max_attempts=int(os.getenv("QUEUE_MAX_ATTEMPTS", "3")),
            retry_base_seconds=int(os.getenv("RETRY_BASE_SECONDS", "5")),
            stale_after_seconds=int(os.getenv("STALE_AFTER_SECONDS", "120")),
            worker_poll_seconds=float(os.getenv("WORKER_POLL_SECONDS", "1")),
        )
