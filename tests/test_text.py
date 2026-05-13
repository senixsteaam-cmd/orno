from app.text import split_telegram_text


def test_split_telegram_text_keeps_short_text_unchanged() -> None:
    assert split_telegram_text("hello", limit=10) == ["hello"]


def test_split_telegram_text_splits_long_text() -> None:
    chunks = split_telegram_text("one two three four", limit=8)

    assert chunks == ["one two", "three", "four"]
    assert all(len(chunk) <= 8 for chunk in chunks)

