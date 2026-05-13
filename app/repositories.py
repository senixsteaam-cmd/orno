from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from app.db import Database


@dataclass(frozen=True, slots=True)
class MemoryMessage:
    role: str
    content: str


class UserRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def upsert_user(
        self,
        telegram_id: int,
        username: str | None,
        first_name: str | None,
        last_name: str | None,
        is_bot: bool,
    ) -> None:
        await self._db.execute(
            """
            INSERT INTO users (telegram_id, username, first_name, last_name, is_bot)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (telegram_id) DO UPDATE SET
                username = EXCLUDED.username,
                first_name = EXCLUDED.first_name,
                last_name = EXCLUDED.last_name,
                is_bot = EXCLUDED.is_bot,
                updated_at = NOW()
            """,
            telegram_id,
            username,
            first_name,
            last_name,
            is_bot,
        )


class SettingsRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def get(self, key: str) -> Any | None:
        row = await self._db.fetchrow(
            "SELECT value::text AS value FROM settings WHERE key = $1",
            key,
        )
        if row is None:
            return None
        return json.loads(row["value"])

    async def get_all(self) -> dict[str, Any]:
        rows = await self._db.fetch("SELECT key, value::text AS value FROM settings")
        return {row["key"]: json.loads(row["value"]) for row in rows}

    async def set(self, key: str, value: Any) -> None:
        await self._db.execute(
            """
            INSERT INTO settings (key, value)
            VALUES ($1, $2::jsonb)
            ON CONFLICT (key) DO UPDATE SET
                value = EXCLUDED.value,
                updated_at = NOW()
            """,
            key,
            json.dumps(value),
        )


class WhitelistRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def add(self, telegram_id: int) -> None:
        await self._db.execute(
            """
            INSERT INTO whitelist (telegram_id)
            VALUES ($1)
            ON CONFLICT (telegram_id) DO NOTHING
            """,
            telegram_id,
        )

    async def remove(self, telegram_id: int) -> None:
        await self._db.execute(
            "DELETE FROM whitelist WHERE telegram_id = $1",
            telegram_id,
        )

    async def contains(self, telegram_id: int) -> bool:
        row = await self._db.fetchrow(
            "SELECT 1 FROM whitelist WHERE telegram_id = $1",
            telegram_id,
        )
        return row is not None

    async def list_ids(self) -> list[int]:
        rows = await self._db.fetch(
            "SELECT telegram_id FROM whitelist ORDER BY telegram_id"
        )
        return [int(row["telegram_id"]) for row in rows]


class MemoryRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def append(self, telegram_id: int, role: str, content: str) -> None:
        await self._db.execute(
            """
            INSERT INTO conversations (telegram_id, role, content)
            VALUES ($1, $2, $3)
            """,
            telegram_id,
            role,
            content,
        )

    async def load_recent(self, telegram_id: int, limit: int) -> list[MemoryMessage]:
        rows = await self._db.fetch(
            """
            SELECT role, content
            FROM (
                SELECT role, content, created_at, id
                FROM conversations
                WHERE telegram_id = $1
                ORDER BY created_at DESC, id DESC
                LIMIT $2
            ) AS recent
            ORDER BY created_at ASC, id ASC
            """,
            telegram_id,
            limit,
        )
        return [
            MemoryMessage(role=row["role"], content=row["content"])
            for row in rows
        ]

