import pytest

from app.constants import OWNER_STATUS_DND
from app.services.settings import normalize_status, normalize_tone, parse_bool


def test_parse_bool_accepts_on_off_values() -> None:
    assert parse_bool("on") is True
    assert parse_bool("off") is False


def test_normalize_status_accepts_dnd_alias() -> None:
    assert normalize_status("dnd") == OWNER_STATUS_DND


def test_normalize_tone_rejects_unknown_value() -> None:
    with pytest.raises(ValueError):
        normalize_tone("loud")

