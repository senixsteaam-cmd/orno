from __future__ import annotations

from app.repositories import MemoryMessage, MemoryRepository
from app.services.settings import SettingsService


class MemoryService:
    def __init__(
        self,
        repository: MemoryRepository,
        settings_service: SettingsService,
    ) -> None:
        self._repository = repository
        self._settings_service = settings_service

    async def load(self, telegram_id: int) -> list[MemoryMessage]:
        if not await self._settings_service.get_bool("memory_enabled"):
            return []
        limit = await self._settings_service.get_int("memory_max_messages")
        return await self._repository.load_recent(telegram_id, max(0, limit))

    async def save_exchange(
        self,
        telegram_id: int,
        user_text: str,
        assistant_text: str,
    ) -> None:
        if not await self._settings_service.get_bool("memory_enabled"):
            return
        await self._repository.append(telegram_id, "user", user_text)
        await self._repository.append(telegram_id, "assistant", assistant_text)

