from app.constants import OWNER_STATUS_BUSY
from app.services.rendering import RenderContext, Renderer


def context(debug: bool, owner: bool) -> RenderContext:
    return RenderContext(
        debug_mode=debug,
        owner_session=owner,
        delay_seconds=1.25,
        auto_mode=True,
        model="test-model",
        tone="neutral",
        owner_status=OWNER_STATUS_BUSY,
    )


def test_system_block_hidden_in_production() -> None:
    output = Renderer().render("hello", context(debug=False, owner=True))

    assert "SYSTEM" not in output
    assert "delay:" not in output


def test_system_block_requires_owner_session() -> None:
    output = Renderer().render("hello", context(debug=True, owner=False))

    assert "SYSTEM" not in output
    assert "delay:" not in output


def test_system_block_visible_for_debug_owner() -> None:
    output = Renderer().render("hello", context(debug=True, owner=True))

    assert "⟡ SYSTEM" in output
    assert "delay: 1.25s" in output

