from __future__ import annotations

import asyncio
import os
from getpass import getpass
from pathlib import Path

from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
from telethon.sessions import StringSession


ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT_DIR / ".env"


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value


def read_required(name: str, *, secret: bool = False) -> str:
    value = os.getenv(name, "").strip()
    if value and value.lower() != "replace-me":
        return value

    prompt = f"{name}: "
    return getpass(prompt).strip() if secret else input(prompt).strip()


async def main() -> None:
    load_dotenv(ENV_FILE)

    api_id_raw = read_required("TELEGRAM_API_ID")
    api_hash = read_required("TELEGRAM_API_HASH", secret=True)
    phone = input("Telegram phone number, with country code: ").strip()

    try:
        api_id = int(api_id_raw)
    except ValueError as exc:
        raise SystemExit("TELEGRAM_API_ID must be a number.") from exc

    client = TelegramClient(StringSession(), api_id, api_hash)
    await client.connect()

    try:
        if not await client.is_user_authorized():
            sent_code = await client.send_code_request(phone)
            code = input("Telegram login code: ").strip()

            try:
                await client.sign_in(phone, code, phone_code_hash=sent_code.phone_code_hash)
            except SessionPasswordNeededError:
                password = getpass("Telegram 2FA password: ")
                await client.sign_in(password=password)

        session = client.session.save()
        print("\nCopy this into your .env file:")
        print(f"TELEGRAM_STRING_SESSION={session}")
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
