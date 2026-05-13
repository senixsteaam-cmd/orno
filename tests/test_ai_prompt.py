from app.constants import OWNER_STATUS_BUSY
from app.services.ai import AIClient


def test_busy_prompt_keeps_conversation_alive_and_adapts_style() -> None:
    messages = AIClient._build_messages(
        AIClient.__new__(AIClient),
        user_text="hello",
        history=[],
        tone="friendly",
        owner_status=OWNER_STATUS_BUSY,
    )

    prompt = messages[0]["content"]

    assert "keep the conversation alive" in prompt
    assert "Adapt to the owner's apparent messaging style" in prompt
    assert "similar language, formality, brevity, punctuation" in prompt
