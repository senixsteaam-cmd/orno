from __future__ import annotations

from dataclasses import dataclass

from redis.asyncio import Redis

from app.config import RuntimeSettings
from app.db import Database
from app.redis_client import create_redis
from app.repositories import (
    MemoryRepository,
    SettingsRepository,
    UserRepository,
    WhitelistRepository,
)
from app.services.ai import AIClient
from app.services.delay import DelayEngine
from app.services.memory import MemoryService
from app.services.rendering import Renderer
from app.services.settings import SettingsService
from app.services.whitelist import WhitelistService


@dataclass(slots=True)
class CoreServices:
    settings: RuntimeSettings
    db: Database
    redis: Redis
    settings_service: SettingsService
    whitelist_service: WhitelistService
    memory_service: MemoryService
    user_repository: UserRepository
    ai_client: AIClient
    delay_engine: DelayEngine
    renderer: Renderer


async def create_core_services(settings: RuntimeSettings) -> CoreServices:
    db = Database(settings.database_url)
    await db.connect()
    await db.init_schema()

    redis = create_redis(settings.redis_url)
    await redis.ping()

    settings_repository = SettingsRepository(db)
    whitelist_repository = WhitelistRepository(db)
    memory_repository = MemoryRepository(db)
    user_repository = UserRepository(db)

    settings_service = SettingsService(
        settings_repository,
        redis,
        initial_defaults={
            "ai_model": settings.default_ai_model,
            "ai_temperature": settings.default_ai_temperature,
        },
    )
    await settings_service.ensure_defaults()

    whitelist_service = WhitelistService(whitelist_repository, redis)
    await whitelist_service.refresh_cache()

    memory_service = MemoryService(memory_repository, settings_service)
    ai_client = AIClient(settings, settings_service)
    delay_engine = DelayEngine(settings_service)
    renderer = Renderer()

    return CoreServices(
        settings=settings,
        db=db,
        redis=redis,
        settings_service=settings_service,
        whitelist_service=whitelist_service,
        memory_service=memory_service,
        user_repository=user_repository,
        ai_client=ai_client,
        delay_engine=delay_engine,
        renderer=renderer,
    )


async def close_core_services(services: CoreServices) -> None:
    await services.ai_client.close()
    await services.redis.aclose()
    await services.db.close()
