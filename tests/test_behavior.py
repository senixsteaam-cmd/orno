from app.constants import OWNER_STATUS_BUSY, OWNER_STATUS_FREE
from app.services.behavior import DecisionContext, should_reply


def test_should_reply_when_whitelisted_auto_and_owner_busy() -> None:
    decision = should_reply(
        DecisionContext(
            sender_id=123,
            auto_mode=True,
            whitelisted=True,
            owner_status=OWNER_STATUS_BUSY,
        )
    )

    assert decision.reply is True
    assert decision.reason == "reply"


def test_should_skip_when_not_whitelisted() -> None:
    decision = should_reply(
        DecisionContext(
            sender_id=123,
            auto_mode=True,
            whitelisted=False,
            owner_status=OWNER_STATUS_BUSY,
        )
    )

    assert decision.reply is False
    assert decision.reason == "not_whitelisted"


def test_should_skip_when_owner_free() -> None:
    decision = should_reply(
        DecisionContext(
            sender_id=123,
            auto_mode=True,
            whitelisted=True,
            owner_status=OWNER_STATUS_FREE,
        )
    )

    assert decision.reply is False
    assert decision.reason == "owner_free"

