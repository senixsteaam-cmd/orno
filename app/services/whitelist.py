from __future__ import annotations

import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.repositories import WhitelistRepository

logger = logging.getLogger(__name__)

WHITELIST_KEY = "whitelist:telegram_ids"


class WhitelistService:
    def __init__(self, repository: WhitelistRepository, redis: Redis) -> None:
        self._repository = repository
        self._redis = redis

    async def refresh_cache(self) -> None:
        ids = await self._repository.list_ids()
        try:
            async with self._redis.pipeline(transaction=True) as pipe:
                pipe.delete(WHITELIST_KEY)
                if ids:
                    pipe.sadd(WHITELIST_KEY, *[str(item) for item in ids])
                await pipe.execute()
        except RedisError as exc:
            logger.warning("Redis whitelist refresh failed: %s", exc)

    async def add(self, telegram_id: int) -> None:
        await self._repository.add(telegram_id)
        try:
            await self._redis.sadd(WHITELIST_KEY, str(telegram_id))
        except RedisError as exc:
            logger.warning("Redis whitelist add failed: %s", exc)

    async def remove(self, telegram_id: int) -> None:
        await self._repository.remove(telegram_id)
        try:
            await self._redis.srem(WHITELIST_KEY, str(telegram_id))
        except RedisError as exc:
            logger.warning("Redis whitelist remove failed: %s", exc)

    async def contains(self, telegram_id: int) -> bool:
        try:
            cached = await self._redis.sismember(WHITELIST_KEY, str(telegram_id))
        except RedisError as exc:
            logger.warning("Redis whitelist read failed: %s", exc)
            return await self._repository.contains(telegram_id)
        if cached:
            return True
        exists = await self._repository.contains(telegram_id)
        if exists:
            try:
                await self._redis.sadd(WHITELIST_KEY, str(telegram_id))
            except RedisError as exc:
                logger.warning("Redis whitelist backfill failed: %s", exc)
        return exists

    async def list_ids(self) -> list[int]:
        return await self._repository.list_ids()

