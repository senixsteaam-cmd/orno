from __future__ import annotations

import asyncio
import random

from app.services.settings import SettingsService


class DelayEngine:
    def __init__(self, settings_service: SettingsService) -> None:
        self._settings_service = settings_service

    async def next_delay(self) -> float:
        minimum = await self._settings_service.get_float("delay_min_seconds")
        maximum = await self._settings_service.get_float("delay_max_seconds")
        minimum = max(0.0, minimum)
        maximum = max(minimum, maximum)
        return random.uniform(minimum, maximum)

    async def sleep(self, delay_seconds: float) -> None:
        await asyncio.sleep(delay_seconds)
