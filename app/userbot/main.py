from __future__ import annotations

import asyncio
import logging

from telethon import TelegramClient, events
from telethon.sessions import StringSession

from app.bootstrap import close_core_services, create_core_services
from app.config import RuntimeSettings
from app.logging_config import configure_logging
from app.userbot.guards import EventGuard
from app.userbot.pipeline import UserbotPipeline

logger = logging.getLogger(__name__)


async def main() -> None:
    settings = RuntimeSettings()
    configure_logging(settings.log_level)
    api_id, api_hash, string_session = settings.require_telegram_credentials()

    services = await create_core_services(settings)
    client = TelegramClient(StringSession(string_session), api_id, api_hash)

    try:
        await client.connect()
        if not await client.is_user_authorized():
            raise RuntimeError(
                "TELEGRAM_STRING_SESSION is not authorized; interactive login is disabled"
            )

        me = await client.get_me()
        guard = EventGuard(services.redis, self_user_id=int(me.id))
        pipeline = UserbotPipeline(services, guard)

        client.add_event_handler(pipeline.handle_event, events.NewMessage(incoming=True))
        logger.info("userbot started as telegram_id=%s", me.id)
        await client.run_until_disconnected()
    finally:
        await client.disconnect()
        await close_core_services(services)


if __name__ == "__main__":
    asyncio.run(main())

