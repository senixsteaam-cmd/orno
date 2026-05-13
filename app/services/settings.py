from __future__ import annotations

import json
import logging
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.constants import OWNER_STATUS_ALIASES, OWNER_STATUSES, TONES
from app.repositories import SettingsRepository

logger = logging.getLogger(__name__)

DEFAULT_SETTINGS: dict[str, Any] = {
    "auto_mode": True,
    "debug_mode": False,
    "memory_enabled": True,
    "memory_max_messages": 20,
    "ai_model": "gpt-4o-mini",
    "ai_temperature": 0.7,
    "style_tone": "neutral",
    "delay_min_seconds": 4.0,
    "delay_max_seconds": 18.0,
    "owner_status": "busy",
}


class SettingsService:
    def __init__(
        self,
        repository: SettingsRepository,
        redis: Redis,
        initial_defaults: dict[str, Any] | None = None,
    ) -> None:
        self._repository = repository
        self._redis = redis
        self._defaults = dict(DEFAULT_SETTINGS)
        if initial_defaults:
            self._defaults.update(initial_defaults)

    async def ensure_defaults(self) -> None:
        for key, value in self._defaults.items():
            if await self._repository.get(key) is None:
                await self.set(key, value)

    async def get(self, key: str) -> Any:
        cached = await self._get_cached(key)
        if cached is not None:
            return cached
        value = await self._repository.get(key)
        if value is None:
            value = self._defaults.get(key)
        if value is not None:
            await self._set_cached(key, value)
        return value

    async def get_all(self) -> dict[str, Any]:
        values = dict(self._defaults)
        values.update(await self._repository.get_all())
        return values

    async def set(self, key: str, value: Any) -> None:
        value = self._normalize_value(key, value)
        await self._repository.set(key, value)
        await self._set_cached(key, value)

    async def get_bool(self, key: str) -> bool:
        return parse_bool(await self.get(key))

    async def get_float(self, key: str) -> float:
        value = await self.get(key)
        return float(value)

    async def get_int(self, key: str) -> int:
        value = await self.get(key)
        return int(value)

    async def get_str(self, key: str) -> str:
        value = await self.get(key)
        return str(value)

    async def set_auto_mode(self, enabled: bool) -> None:
        await self.set("auto_mode", enabled)

    async def set_debug_mode(self, enabled: bool) -> None:
        await self.set("debug_mode", enabled)

    async def set_memory_enabled(self, enabled: bool) -> None:
        await self.set("memory_enabled", enabled)

    async def set_owner_status(self, status: str) -> None:
        await self.set("owner_status", normalize_status(status))

    async def set_style_tone(self, tone: str) -> None:
        await self.set("style_tone", normalize_tone(tone))

    async def _get_cached(self, key: str) -> Any | None:
        try:
            raw = await self._redis.get(self._cache_key(key))
        except RedisError as exc:
            logger.warning("Redis settings read failed: %s", exc)
            return None
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def _set_cached(self, key: str, value: Any) -> None:
        try:
            await self._redis.set(self._cache_key(key), json.dumps(value), ex=3600)
        except RedisError as exc:
            logger.warning("Redis settings write failed: %s", exc)

    @staticmethod
    def _cache_key(key: str) -> str:
        return f"settings:{key}"

    @staticmethod
    def _normalize_value(key: str, value: Any) -> Any:
        if key in {"auto_mode", "debug_mode", "memory_enabled"}:
            return parse_bool(value)
        if key in {"delay_min_seconds", "delay_max_seconds", "ai_temperature"}:
            return float(value)
        if key == "memory_max_messages":
            return int(value)
        if key == "owner_status":
            return normalize_status(str(value))
        if key == "style_tone":
            return normalize_tone(str(value))
        if key == "ai_model":
            text = str(value).strip()
            if not text:
                raise ValueError("ai_model cannot be empty")
            return text
        return value


def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on", "enable", "enabled"}:
        return True
    if text in {"0", "false", "no", "off", "disable", "disabled"}:
        return False
    raise ValueError(f"invalid boolean value: {value}")


def normalize_status(status: str) -> str:
    value = OWNER_STATUS_ALIASES.get(status.strip().lower())
    if value not in OWNER_STATUSES:
        raise ValueError("status must be one of: free, busy, dnd")
    return value


def normalize_tone(tone: str) -> str:
    value = tone.strip().lower()
    if value not in TONES:
        raise ValueError("tone must be one of: neutral, friendly, cold, chaotic")
    return value
