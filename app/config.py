from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class RuntimeSettings(BaseSettings):
    owner_id: int = Field(..., description="Telegram user id allowed to use control bot")

    control_bot_token: str | None = None

    telegram_api_id: int | None = None
    telegram_api_hash: str | None = None
    telegram_string_session: str | None = None

    database_url: str = "postgresql://orno:orno@postgres:5432/orno"
    redis_url: str = "redis://redis:6379/0"

    ai_api_key: str | None = None
    ai_api_base: str = "https://api.openai.com/v1"
    default_ai_model: str = "gpt-4o-mini"
    default_ai_temperature: float = 0.7

    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    def require_control_bot_token(self) -> str:
        if not self.control_bot_token:
            raise RuntimeError("CONTROL_BOT_TOKEN is required for control bot")
        return self.control_bot_token

    def require_telegram_credentials(self) -> tuple[int, str, str]:
        if not self.telegram_api_id:
            raise RuntimeError("TELEGRAM_API_ID is required for userbot")
        if not self.telegram_api_hash:
            raise RuntimeError("TELEGRAM_API_HASH is required for userbot")
        if not self.telegram_string_session:
            raise RuntimeError(
                "TELEGRAM_STRING_SESSION is required; runtime authorization is not allowed"
            )
        return (
            self.telegram_api_id,
            self.telegram_api_hash,
            self.telegram_string_session,
        )

