import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from async_bus import (
    AsyncEventBus,
    Event,
    HandlerNotFoundError,
    logging_middleware,
    retry_middleware,
)


@pytest.fixture
def bus():
    return AsyncEventBus()


@pytest.mark.asyncio
async def test_subscribe_and_publish(bus):
    seen = []
    bus.subscribe("user.created", lambda e: seen.append(e.payload["id"]))
    await bus.publish(Event("user.created", {"id": 7}))
    assert seen == [7]


@pytest.mark.asyncio
async def test_priority_ordering(bus):
    order = []
    bus.subscribe("evt", lambda e: order.append("low"), priority=1)
    bus.subscribe("evt", lambda e: order.append("high"), priority=10)
    await bus.publish(Event("evt"))
    assert order == ["high", "low"]


@pytest.mark.asyncio
async def test_no_handler_raises(bus):
    with pytest.raises(HandlerNotFoundError):
        await bus.publish(Event("ghost"))


@pytest.mark.asyncio
async def test_publish_quiet_swallows(bus):
    result = await bus.publish_quiet(Event("nobody.listens"))
    assert result == []


@pytest.mark.asyncio
async def test_unsubscribe(bus):
    async def handler(e):
        return 1

    bus.subscribe("x", handler)
    assert bus.unsubscribe("x", handler) is True
    assert bus.unsubscribe("x", handler) is False
    assert bus.subscription_count("x") == 0


@pytest.mark.asyncio
async def test_middleware_logging(bus):
    log = []
    bus2 = AsyncEventBus(middleware=[logging_middleware(log.append)])
    bus2.subscribe("m", lambda e: "ok")
    await bus2.publish(Event("m"))
    assert log == ["-> m", "<- m"]


@pytest.mark.asyncio
async def test_retry_middleware_recovers():
    calls = {"n": 0}

    async def flaky_handler(e):
        calls["n"] += 1
        if calls["n"] < 2:
            raise ValueError("transient")
        return "recovered"

    bus = AsyncEventBus(middleware=[retry_middleware(max_attempts=3)])
    bus.subscribe("r", flaky_handler)
    result = await bus.publish(Event("r"))
    assert result == ["recovered"]
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_event_age(bus):
    e = Event("aged", {})
    await asyncio.sleep(0.05)
    assert e.age_seconds >= 0.04


def test_event_types_sorted(bus):
    bus.subscribe("b", lambda e: None)
    bus.subscribe("a", lambda e: None)
    assert bus.event_types == ("a", "b")


@pytest.mark.asyncio
async def test_history_records(bus):
    bus.subscribe("h", lambda e: 1)
    await bus.publish(Event("h"))
    await bus.publish(Event("h"))
    assert bus.history == (("h", 1), ("h", 1))
