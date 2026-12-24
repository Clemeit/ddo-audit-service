"""
Feature flags for this service, stored as rows in the ``config`` table (``is_enabled``).

Each process keeps the flags in memory and refreshes them in the background, so checking
one costs nothing and a change takes effect within REFRESH_INTERVAL_SECONDS.
"""

import asyncio
import logging

import services.postgres as postgres_client

logger = logging.getLogger(__name__)

REFRESH_INTERVAL_SECONDS = 15

_flags: dict[str, bool] = {}


def is_enabled(key: str, default: bool = False) -> bool:
    """Whether a flag is on. ``default`` applies when the flag has no row (or none loaded yet)."""
    return _flags.get(key, default)


async def async_refresh() -> None:
    """Reload every flag. Raises on a database error, leaving the current values in place."""
    global _flags
    config = await asyncio.to_thread(postgres_client.get_config)
    _flags = {key: row["is_enabled"] for key, row in config.items()}


async def async_try_refresh() -> None:
    """Reload every flag, or log the failure and keep the last known values."""
    try:
        await async_refresh()
    except Exception:
        logger.exception("Feature flag refresh failed; keeping the last known values")


async def async_run_refresh_loop() -> None:
    """Background task: refresh the flags once per interval, forever."""
    while True:
        await asyncio.sleep(REFRESH_INTERVAL_SECONDS)
        await async_try_refresh()
