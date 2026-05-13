from __future__ import annotations

from dataclasses import dataclass

from app.constants import OWNER_STATUS_FREE


@dataclass(frozen=True, slots=True)
class DecisionContext:
    sender_id: int
    auto_mode: bool
    whitelisted: bool
    owner_status: str
    is_duplicate: bool = False
    is_self: bool = False
    is_bot: bool = False
    has_text: bool = True


@dataclass(frozen=True, slots=True)
class Decision:
    reply: bool
    reason: str


def should_reply(context: DecisionContext) -> Decision:
    if context.is_duplicate:
        return Decision(False, "duplicate")
    if context.is_self:
        return Decision(False, "self_message")
    if context.is_bot:
        return Decision(False, "bot_sender")
    if not context.has_text:
        return Decision(False, "empty_message")
    if not context.whitelisted:
        return Decision(False, "not_whitelisted")
    if not context.auto_mode:
        return Decision(False, "auto_mode_off")
    if context.owner_status == OWNER_STATUS_FREE:
        return Decision(False, "owner_free")
    return Decision(True, "reply")

