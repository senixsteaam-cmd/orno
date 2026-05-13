from __future__ import annotations

import logging
from typing import Any

from app.bootstrap import CoreServices
from app.services.behavior import DecisionContext, should_reply
from app.services.rendering import RenderContext
from app.text import split_telegram_text
from app.userbot.guards import EventGuard

logger = logging.getLogger(__name__)


class UserbotPipeline:
    def __init__(self, services: CoreServices, guard: EventGuard) -> None:
        self._services = services
        self._guard = guard

    async def handle_event(self, event: Any) -> None:
        try:
            await self._handle_event(event)
        except Exception:
            logger.exception("userbot pipeline failed")

    async def _handle_event(self, event: Any) -> None:
        guard_result = await self._guard.check(event)
        if not guard_result.allowed:
            logger.info("event skipped by guard: %s", guard_result.reason)
            return

        sender = guard_result.sender
        sender_id = int(sender.id)
        user_text = (event.raw_text or "").strip()

        owner_status = await self._services.settings_service.get_str("owner_status")
        whitelisted = await self._services.whitelist_service.contains(sender_id)
        auto_mode = await self._services.settings_service.get_bool("auto_mode")

        await self._services.user_repository.upsert_user(
            telegram_id=sender_id,
            username=getattr(sender, "username", None),
            first_name=getattr(sender, "first_name", None),
            last_name=getattr(sender, "last_name", None),
            is_bot=bool(getattr(sender, "bot", False)),
        )

        decision = should_reply(
            DecisionContext(
                sender_id=sender_id,
                auto_mode=auto_mode,
                whitelisted=whitelisted,
                owner_status=owner_status,
                is_duplicate=guard_result.duplicate,
                is_self=False,
                is_bot=bool(getattr(sender, "bot", False)),
                has_text=bool(user_text),
            )
        )
        if not decision.reply:
            logger.info("message from %s skipped: %s", sender_id, decision.reason)
            return

        delay_seconds = await self._services.delay_engine.next_delay()
        logger.info("reply to %s scheduled after %.2fs", sender_id, delay_seconds)
        await self._services.delay_engine.sleep(delay_seconds)

        history = await self._services.memory_service.load(sender_id)
        ai_reply = await self._services.ai_client.generate_reply(
            user_text=user_text,
            history=history,
            owner_status=owner_status,
        )

        debug_mode = await self._services.settings_service.get_bool("debug_mode")
        model = await self._services.settings_service.get_str("ai_model")
        tone = await self._services.settings_service.get_str("style_tone")
        rendered = self._services.renderer.render(
            ai_reply,
            RenderContext(
                debug_mode=debug_mode,
                owner_session=sender_id == self._services.settings.owner_id,
                delay_seconds=delay_seconds,
                auto_mode=auto_mode,
                model=model,
                tone=tone,
                owner_status=owner_status,
            ),
        )

        for chunk in split_telegram_text(rendered):
            await event.respond(chunk, parse_mode=None)
        await self._services.memory_service.save_exchange(
            telegram_id=sender_id,
            user_text=user_text,
            assistant_text=ai_reply,
        )
        logger.info("reply sent to %s", sender_id)
