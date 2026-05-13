from __future__ import annotations

import asyncio
import contextlib
import logging

from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command

from app.bootstrap import close_core_services, create_core_services
from app.config import RuntimeSettings
from app.control_bot import handlers
from app.control_bot.filters import OwnerFilter
from app.control_bot.lock import PollingLock
from app.logging_config import configure_logging

logger = logging.getLogger(__name__)


async def main() -> None:
    settings = RuntimeSettings()
    configure_logging(settings.log_level)
    bot_token = settings.require_control_bot_token()

    services = await create_core_services(settings)
    polling_lock = PollingLock(services.redis, "controlbot:polling_lock")
    bot: Bot | None = None
    if not await polling_lock.acquire():
        await close_core_services(services)
        raise RuntimeError("another control bot polling process is already running")

    try:
        handlers.set_services(
            handlers.ControlServices(
                settings_service=services.settings_service,
                whitelist_service=services.whitelist_service,
            )
        )

        bot = Bot(
            token=bot_token,
            default=DefaultBotProperties(parse_mode="HTML"),
        )
        dispatcher = Dispatcher()
        router = Router(name="control")
        owner = OwnerFilter(settings.owner_id)

        router.message.register(handlers.help_handler, owner, Command("help", "start"))
        router.message.register(handlers.status_handler, owner, Command("status"))
        router.message.register(handlers.mode_handler, owner, Command("mode"))
        router.message.register(handlers.whitelist_handler, owner, Command("whitelist"))
        router.message.register(handlers.ai_handler, owner, Command("ai"))
        router.message.register(handlers.delay_handler, owner, Command("delay"))
        router.message.register(handlers.memory_handler, owner, Command("memory"))
        router.message.register(handlers.style_handler, owner, Command("style"))
        router.message.register(handlers.debug_handler, owner, Command("debug"))
        router.message.register(handlers.unknown_handler, owner)

        dispatcher.include_router(router)

        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("control bot polling started")
        polling_task = asyncio.create_task(dispatcher.start_polling(bot))
        lock_task = asyncio.create_task(polling_lock.wait_lost())
        done, _ = await asyncio.wait(
            {polling_task, lock_task},
            return_when=asyncio.FIRST_COMPLETED,
        )
        if lock_task in done:
            polling_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await polling_task
            raise RuntimeError("control bot polling lock was lost")
        lock_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await lock_task
        await polling_task
    finally:
        if bot is not None:
            await bot.session.close()
        await polling_lock.release()
        await close_core_services(services)


if __name__ == "__main__":
    asyncio.run(main())
