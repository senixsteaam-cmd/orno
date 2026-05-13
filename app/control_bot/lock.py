from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid

from redis.asyncio import Redis

logger = logging.getLogger(__name__)


class PollingLock:
    def __init__(self, redis: Redis, key: str, ttl_seconds: int = 60) -> None:
        self._redis = redis
        self._key = key
        self._ttl_seconds = ttl_seconds
        self._token = uuid.uuid4().hex
        self._task: asyncio.Task[None] | None = None
        self._lost_event = asyncio.Event()

    async def acquire(self) -> bool:
        acquired = await self._redis.set(
            self._key,
            self._token,
            ex=self._ttl_seconds,
            nx=True,
        )
        if not acquired:
            return False
        self._task = asyncio.create_task(self._refresh_loop())
        return True

    async def wait_lost(self) -> None:
        await self._lost_event.wait()

    async def release(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        try:
            await self._redis.eval(
                """
                if redis.call("GET", KEYS[1]) == ARGV[1] then
                    return redis.call("DEL", KEYS[1])
                end
                return 0
                """,
                1,
                self._key,
                self._token,
            )
        except Exception:
            logger.warning("control bot polling lock release failed", exc_info=True)

    async def _refresh_loop(self) -> None:
        while True:
            await asyncio.sleep(max(1, self._ttl_seconds // 3))
            try:
                refreshed = await self._redis.eval(
                    """
                    if redis.call("GET", KEYS[1]) == ARGV[1] then
                        return redis.call("EXPIRE", KEYS[1], ARGV[2])
                    end
                    return 0
                    """,
                    1,
                    self._key,
                    self._token,
                    self._ttl_seconds,
                )
            except Exception:
                logger.exception("control bot polling lock refresh failed")
                self._lost_event.set()
                return
            if not refreshed:
                logger.error("control bot polling lock was lost")
                self._lost_event.set()
                return
