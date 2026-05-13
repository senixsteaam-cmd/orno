from __future__ import annotations

import logging
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class GuardResult:
    allowed: bool
    reason: str
    sender: Any | None = None
    duplicate: bool = False


class EventGuard:
    def __init__(
        self,
        redis: Redis,
        self_user_id: int,
        ttl_seconds: int = 600,
        local_cache_limit: int = 5000,
    ) -> None:
        self._redis = redis
        self._self_user_id = self_user_id
        self._ttl_seconds = ttl_seconds
        self._local_cache_limit = local_cache_limit
        self._local_seen: OrderedDict[str, float] = OrderedDict()

    async def check(self, event: Any) -> GuardResult:
        if getattr(event, "out", False):
            return GuardResult(False, "self_message")
        if not getattr(event, "is_private", False):
            return GuardResult(False, "not_private")

        text = (getattr(event, "raw_text", "") or "").strip()
        if not text:
            return GuardResult(False, "empty_message")

        sender = await event.get_sender()
        if sender is None:
            return GuardResult(False, "sender_missing")
        if int(getattr(sender, "id", 0)) == self._self_user_id:
            return GuardResult(False, "self_message", sender=sender)
        if bool(getattr(sender, "bot", False)):
            return GuardResult(False, "bot_sender", sender=sender)

        if await self._is_duplicate(event):
            return GuardResult(False, "duplicate", sender=sender, duplicate=True)

        return GuardResult(True, "ok", sender=sender)

    async def _is_duplicate(self, event: Any) -> bool:
        key = f"dedupe:{getattr(event, 'chat_id', 'unknown')}:{getattr(event, 'id', 'unknown')}"
        try:
            inserted = await self._redis.set(key, "1", ex=self._ttl_seconds, nx=True)
            return not bool(inserted)
        except RedisError as exc:
            logger.warning("Redis dedupe failed; local cache is used: %s", exc)
            return self._is_duplicate_local(key)

    def _is_duplicate_local(self, key: str) -> bool:
        now = time.monotonic()
        expired_before = now - self._ttl_seconds
        while self._local_seen:
            _, timestamp = next(iter(self._local_seen.items()))
            if timestamp >= expired_before:
                break
            self._local_seen.popitem(last=False)
        if key in self._local_seen:
            return True
        self._local_seen[key] = now
        while len(self._local_seen) > self._local_cache_limit:
            self._local_seen.popitem(last=False)
        return False

