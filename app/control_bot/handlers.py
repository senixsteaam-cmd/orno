from __future__ import annotations

from dataclasses import dataclass
from html import escape

from aiogram.types import Message

from app.services.settings import normalize_status, normalize_tone, parse_bool


@dataclass(slots=True)
class ControlServices:
    settings_service: object
    whitelist_service: object


_services: ControlServices | None = None


def set_services(services: ControlServices) -> None:
    global _services
    _services = services


def services() -> ControlServices:
    if _services is None:
        raise RuntimeError("control services are not initialized")
    return _services


async def help_handler(message: Message) -> None:
    await message.answer(
        "\n".join(
            [
                "<b>Commands</b>",
                "/help - command list",
                "/status [free|busy|dnd] - owner status",
                "/mode [on|off] - auto replies",
                "/whitelist add|remove|list [telegram_id] - access list",
                "/ai model &lt;name&gt; | temp &lt;0..2&gt; - AI settings",
                "/delay &lt;min&gt; &lt;max&gt; - random delay seconds",
                "/memory [on|off] - dialogue memory",
                "/style [neutral|friendly|cold|chaotic] - output tone",
                "/debug [on|off] - owner-only system block",
            ]
        )
    )


async def status_handler(message: Message) -> None:
    args = _args(message)
    settings = services().settings_service
    if not args:
        status = await settings.get_str("owner_status")
        await message.answer(f"status: <code>{escape(status)}</code>")
        return
    try:
        status = normalize_status(args[0])
        await settings.set_owner_status(status)
    except ValueError as exc:
        await message.answer(str(exc))
        return
    await message.answer(f"status set to <code>{escape(status)}</code>")


async def mode_handler(message: Message) -> None:
    args = _args(message)
    settings = services().settings_service
    if not args:
        enabled = await settings.get_bool("auto_mode")
        await message.answer(f"auto_mode: <code>{'on' if enabled else 'off'}</code>")
        return
    try:
        enabled = parse_bool(args[0])
        await settings.set_auto_mode(enabled)
    except ValueError as exc:
        await message.answer(str(exc))
        return
    await message.answer(f"auto_mode set to <code>{'on' if enabled else 'off'}</code>")


async def whitelist_handler(message: Message) -> None:
    args = _args(message)
    whitelist = services().whitelist_service

    if not args or args[0] == "list":
        ids = await whitelist.list_ids()
        if not ids:
            await message.answer("whitelist is empty")
            return
        await message.answer("\n".join(f"<code>{item}</code>" for item in ids))
        return

    if len(args) < 2 or args[0] not in {"add", "remove"}:
        await message.answer("usage: /whitelist add|remove|list [telegram_id]")
        return

    try:
        telegram_id = int(args[1])
    except ValueError:
        await message.answer("telegram_id must be numeric")
        return

    if args[0] == "add":
        await whitelist.add(telegram_id)
        await message.answer(f"whitelisted: <code>{telegram_id}</code>")
    else:
        await whitelist.remove(telegram_id)
        await message.answer(f"removed: <code>{telegram_id}</code>")


async def ai_handler(message: Message) -> None:
    args = _args(message)
    settings = services().settings_service
    if not args:
        model = await settings.get_str("ai_model")
        temperature = await settings.get_float("ai_temperature")
        await message.answer(
            f"model: <code>{escape(model)}</code>\ntemperature: <code>{temperature}</code>"
        )
        return

    if len(args) < 2 or args[0] not in {"model", "temp"}:
        await message.answer("usage: /ai model <name> | temp <0..2>")
        return

    if args[0] == "model":
        model = " ".join(args[1:]).strip()
        try:
            await settings.set("ai_model", model)
        except ValueError as exc:
            await message.answer(str(exc))
            return
        await message.answer(f"model set to <code>{escape(model)}</code>")
        return

    try:
        temperature = float(args[1])
    except ValueError:
        await message.answer("temperature must be numeric")
        return
    if not 0 <= temperature <= 2:
        await message.answer("temperature must be between 0 and 2")
        return
    await settings.set("ai_temperature", temperature)
    await message.answer(f"temperature set to <code>{temperature}</code>")


async def delay_handler(message: Message) -> None:
    args = _args(message)
    settings = services().settings_service
    if not args:
        minimum = await settings.get_float("delay_min_seconds")
        maximum = await settings.get_float("delay_max_seconds")
        await message.answer(f"delay: <code>{minimum}</code>..<code>{maximum}</code>s")
        return

    if len(args) != 2:
        await message.answer("usage: /delay <min> <max>")
        return

    try:
        minimum = float(args[0])
        maximum = float(args[1])
    except ValueError:
        await message.answer("delay values must be numeric")
        return
    if minimum < 0 or maximum < minimum:
        await message.answer("delay must satisfy 0 <= min <= max")
        return
    await settings.set("delay_min_seconds", minimum)
    await settings.set("delay_max_seconds", maximum)
    await message.answer(f"delay set to <code>{minimum}</code>..<code>{maximum}</code>s")


async def memory_handler(message: Message) -> None:
    args = _args(message)
    settings = services().settings_service
    if not args:
        enabled = await settings.get_bool("memory_enabled")
        await message.answer(f"memory: <code>{'on' if enabled else 'off'}</code>")
        return
    try:
        enabled = parse_bool(args[0])
        await settings.set_memory_enabled(enabled)
    except ValueError as exc:
        await message.answer(str(exc))
        return
    await message.answer(f"memory set to <code>{'on' if enabled else 'off'}</code>")


async def style_handler(message: Message) -> None:
    args = _args(message)
    settings = services().settings_service
    if not args:
        tone = await settings.get_str("style_tone")
        await message.answer(f"style: <code>{escape(tone)}</code>")
        return
    try:
        tone = normalize_tone(args[0])
        await settings.set_style_tone(tone)
    except ValueError as exc:
        await message.answer(str(exc))
        return
    await message.answer(f"style set to <code>{escape(tone)}</code>")


async def debug_handler(message: Message) -> None:
    args = _args(message)
    settings = services().settings_service
    if not args:
        enabled = await settings.get_bool("debug_mode")
        await message.answer(f"debug: <code>{'on' if enabled else 'off'}</code>")
        return
    try:
        enabled = parse_bool(args[0])
        await settings.set_debug_mode(enabled)
    except ValueError as exc:
        await message.answer(str(exc))
        return
    await message.answer(f"debug set to <code>{'on' if enabled else 'off'}</code>")


async def unknown_handler(message: Message) -> None:
    await message.answer("unknown command; use /help")


def _args(message: Message) -> list[str]:
    text = message.text or ""
    parts = text.split()
    return parts[1:]
