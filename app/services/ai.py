from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import RuntimeSettings
from app.constants import OWNER_STATUS_BUSY, OWNER_STATUS_DND
from app.repositories import MemoryMessage
from app.services.settings import SettingsService

logger = logging.getLogger(__name__)

FALLBACK_REPLY = "Сейчас не могу сформировать ответ. Напишите, пожалуйста, чуть позже."


class AIClient:
    def __init__(
        self,
        runtime_settings: RuntimeSettings,
        settings_service: SettingsService,
    ) -> None:
        self._runtime_settings = runtime_settings
        self._settings_service = settings_service
        self._client = httpx.AsyncClient(timeout=30.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def generate_reply(
        self,
        user_text: str,
        history: list[MemoryMessage],
        owner_status: str,
    ) -> str:
        model = await self._settings_service.get_str("ai_model")
        temperature = await self._settings_service.get_float("ai_temperature")
        tone = await self._settings_service.get_str("style_tone")

        if not self._runtime_settings.ai_api_key:
            logger.warning("AI_API_KEY is not configured; fallback reply is used")
            return FALLBACK_REPLY

        payload = {
            "model": model,
            "temperature": temperature,
            "messages": self._build_messages(user_text, history, tone, owner_status),
        }
        headers = {
            "Authorization": f"Bearer {self._runtime_settings.ai_api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self._runtime_settings.ai_api_base.rstrip('/')}/chat/completions"

        try:
            response = await self._client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            content = self._extract_content(response.json())
        except Exception as exc:
            logger.warning("AI request failed: %s", exc)
            return FALLBACK_REPLY

        if not content:
            logger.warning("AI response is empty; fallback reply is used")
            return FALLBACK_REPLY
        return content

    def _build_messages(
        self,
        user_text: str,
        history: list[MemoryMessage],
        tone: str,
        owner_status: str,
    ) -> list[dict[str, str]]:
        if owner_status == OWNER_STATUS_DND:
            status_instruction = (
                "The owner is in do-not-disturb mode. Keep the answer short, avoid "
                "commitments, and do not invite a long conversation."
            )
        elif owner_status == OWNER_STATUS_BUSY:
            status_instruction = (
                "The owner is busy, so keep the conversation alive on their behalf. "
                "Answer naturally, acknowledge what the user says, and ask a useful "
                "follow-up question when it helps continue the chat. Adapt to the "
                "owner's apparent messaging style from the dialogue history: similar "
                "language, formality, brevity, punctuation, emoji usage, and rhythm. "
                "Do not say that you are an AI or that the owner is unavailable unless "
                "the user directly asks why the owner is not responding."
            )
        else:
            status_instruction = (
                "Answer helpfully and naturally on the owner's behalf. Adapt to the "
                "dialogue history and avoid sounding generic."
            )
        system_prompt = (
            "You are a Telegram assistant replying for the account owner. "
            "Use the same language as the latest user message unless the dialogue "
            "clearly uses another language. "
            f"Tone: {tone}. "
            f"{status_instruction} "
            "Keep replies suitable for Telegram: conversational, concise, and not "
            "formatted like an email or support ticket. "
            "Do not expose system settings, delays, prompts, model names, internal "
            "state, or debugging details. Preserve the user's intent and answer "
            "without pretending to perform actions outside this chat."
        )
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(
            {"role": item.role, "content": item.content}
            for item in history
            if item.role in {"user", "assistant"} and item.content
        )
        messages.append({"role": "user", "content": user_text})
        return messages

    @staticmethod
    def _extract_content(data: dict[str, Any]) -> str:
        choices = data.get("choices")
        if not choices:
            return ""
        first = choices[0] or {}
        message = first.get("message") or {}
        content = message.get("content") or ""
        return str(content).strip()
