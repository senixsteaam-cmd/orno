import asyncio

from app.services.delay import DelayEngine


class FakeSettings:
    def __init__(self, values: dict[str, float]) -> None:
        self._values = values

    async def get_float(self, key: str) -> float:
        return self._values[key]


def test_next_delay_uses_configured_range_without_upper_cap() -> None:
    settings = FakeSettings(
        {
            "delay_min_seconds": 4.0,
            "delay_max_seconds": 18.0,
        }
    )
    engine = DelayEngine(settings)  # type: ignore[arg-type]

    delay = asyncio.run(engine.next_delay())

    assert 4.0 <= delay <= 18.0
