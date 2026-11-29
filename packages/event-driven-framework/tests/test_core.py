import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from event_framework import (
    CounterProjection,
    Event,
    InMemoryBus,
    ProjectionBase,
    ProjectionError,
    ReplayLog,
    SagaFailedError,
    SagaRunner,
    StepDefinition,
)


def test_bus_routes_to_registered_handlers():
    bus = InMemoryBus()
    received = []
    bus.on("user.created", received.append)
    delivered = bus.publish(Event("user.created", {"id": 1}))
    assert delivered == 1
    assert received[0].payload["id"] == 1


def test_bus_no_subscriber_is_silent():
    assert InMemoryBus().publish(Event("nobody.cares")) == 0


def test_handler_failure_goes_to_dead_letters():
    bus = InMemoryBus()
    def broken(event):
        raise ValueError("boom")
    bus.on("x.y", broken)
    bus.publish(Event("x.y"))
    assert bus.dead_letter_count == 1


def test_derived_event_keeps_correlation():
    root = Event("root")
    child = root.derive("child", {})
    assert child.correlation_id == root.correlation_id


def test_saga_runs_all_steps_in_order():
    runner = SagaRunner(InMemoryBus())
    order = []
    steps = [
        StepDefinition("first", lambda c: {**c, "v": 1},
                       lambda c: None),
        StepDefinition("second", lambda c: {**c, "v": c["v"] + 1},
                       lambda c: None),
    ]
    for step in steps:
        original_action = step.action
        step.action = lambda c, oa=original_action, n=step.name: (
            order.append(n) or oa(c)
        )
    result = runner.run("demo", steps, {"v": 0})
    assert result["v"] == 2
    assert order == ["first", "second"]


def test_saga_compensates_on_failure():
    bus = InMemoryBus()
    compensated = []
    steps = [
        StepDefinition("reserve", lambda c: {**c}, lambda c: compensated.append("reserve")),
        StepDefinition("charge", lambda c: (_ for _ in ()).throw(RuntimeError("declined")),
                       lambda c: compensated.append("charge")),
    ]
    with pytest.raises(SagaFailedError) as excinfo:
        SagaRunner(bus).run("payment", steps, {})
    assert excinfo.value.failed_step == "charge"
    assert compensated == ["reserve"]
    assert bus.dead_letter_count >= 0


def test_saga_failure_publishes_failure_event():
    bus = InMemoryBus()
    failures = []
    bus.on("saga.payment.failed", failures.append)
    steps = [
        StepDefinition("boom_step", lambda c: (_ for _ in ()).throw(ValueError("bad")),
                       lambda c: None),
    ]
    with pytest.raises(SagaFailedError):
        SagaRunner(bus).run("payment", steps, {})
    assert len(failures) == 1
    assert failures[0].payload["step"] == "boom_step"


def test_projection_counts_watched_events():
    bus = InMemoryBus()
    projection = CounterProjection(bus, watched_type="order.placed")
    bus.on("order.placed", projection.handle)
    bus.publish(Event("order.placed"))
    bus.publish(Event("order.placed"))
    bus.publish(Event("other.thing"))
    assert projection.count == 2
    assert projection.version == 2


def test_projection_base_requires_apply():
    bus = InMemoryBus()
    bare = ProjectionBase(bus)
    with pytest.raises(ProjectionError):
        bare.handle(Event("anything"))


def test_replay_log_resends_events():
    source_bus = InMemoryBus()
    log = ReplayLog()
    log.record(Event("e.one"))
    log.record(Event("e.two"))

    target_bus = InMemoryBus()
    seen = []
    target_bus.on("e.one", seen.append)
    target_bus.on("e.two", seen.append)

    replayed = log.replay(target_bus)
    assert replayed == 2
    assert len(seen) == 2


def test_replay_up_to_sequence():
    log = ReplayLog()
    for i in range(5):
        log.record(Event(f"e.{i}"))
    log.assign_sequences()
    target = InMemoryBus()
    count = log.replay(target, up_to_sequence=3)
    assert count == 3


def test_published_count_tracks_volume():
    bus = InMemoryBus()
    bus.publish(Event("a"))
    bus.publish(Event("b"))
    assert bus.published_count == 2
