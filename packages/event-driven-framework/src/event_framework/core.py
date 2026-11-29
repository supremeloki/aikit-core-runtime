from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence


class FrameworkError(Exception):
    pass


class SagaFailedError(FrameworkError):
    def __init__(self, saga_name: str, failed_step: str, cause: Exception) -> None:
        super().__init__(f"saga {saga_name!r} failed at {failed_step!r}: {cause}")
        self.saga_name = saga_name
        self.failed_step = failed_step
        self.cause = cause


class ProjectionError(FrameworkError):
    pass


@dataclass(frozen=True)
class Event:
    event_type: str
    payload: dict[str, Any] = field(default_factory=dict)
    correlation_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    sequence: int = 0
    occurred_at: float = field(default_factory=time.time)

    def derive(self, event_type: str, payload: dict[str, Any]) -> "Event":
        return Event(event_type=event_type, payload=payload,
                     correlation_id=self.correlation_id)


Handler = Callable[[Event], None]


class InMemoryBus:
    def __init__(self) -> None:
        self._routes: dict[str, list[Handler]] = {}
        self._dead_letters: list[Event] = []
        self.published_count = 0

    def on(self, event_type: str, handler: Handler) -> None:
        handlers = self._routes.setdefault(event_type, [])
        if handler not in handlers:
            handlers.append(handler)

    def publish(self, event: Event) -> int:
        self.published_count += 1
        delivered = 0
        for handler in self._routes.get(event.event_type, []):
            try:
                handler(event)
                delivered += 1
            except Exception:
                self._dead_letters.append(event)
        return delivered

    @property
    def dead_letter_count(self) -> int:
        return len(self._dead_letters)


@dataclass
class StepDefinition:
    name: str
    action: Callable[[dict[str, Any]], dict[str, Any]]
    compensate: Callable[[dict[str, Any]], None]


class SagaRunner:
    def __init__(self, bus: InMemoryBus) -> None:
        self._bus = bus

    def run(self, saga_name: str, steps: Sequence[StepDefinition],
            initial_context: dict[str, Any]) -> dict[str, Any]:
        completed: list[tuple[StepDefinition, dict[str, Any]]] = []
        context = dict(initial_context)
        for step in steps:
            before = dict(context)
            try:
                context = step.action(context) or context
                completed.append((step, before))
                self._bus.publish(Event(
                    f"saga.{saga_name}.step.completed",
                    {"step": step.name},
                    correlation_id=str(context.get("correlation_id", "")),
                ))
            except Exception as exc:
                for done_step, snapshot in reversed(completed):
                    try:
                        done_step.compensate(snapshot)
                    except Exception:
                        pass
                failure = Event(
                    f"saga.{saga_name}.failed",
                    {"step": step.name, "error": str(exc)},
                )
                self._bus.publish(failure)
                raise SagaFailedError(saga_name, step.name, exc) from exc
        return context


class ProjectionBase:
    def __init__(self, bus: InMemoryBus) -> None:
        self._bus = bus
        self.version = 0

    def handle(self, event: Event) -> None:
        self.apply(event)
        self.version += 1

    def apply(self, event: Event) -> None:
        raise ProjectionError("subclasses must implement apply()")


class CounterProjection(ProjectionBase):
    def __init__(self, bus: InMemoryBus, watched_type: str) -> None:
        super().__init__(bus)
        self.watched_type = watched_type
        self.count = 0

    def apply(self, event: Event) -> None:
        if event.event_type == self.watched_type:
            self.count += 1


class ReplayLog:
    def __init__(self) -> None:
        self._events: list[Event] = []

    def record(self, event: Event) -> None:
        self._events.append(event)

    def replay(self, bus: InMemoryBus, up_to_sequence: int | None = None) -> int:
        replayed = 0
        limit = up_to_sequence if up_to_sequence is not None else float("inf")
        for event in self._events:
            if event.sequence > limit:
                break
            bus.publish(event)
            replayed += 1
        return replayed

    def size(self) -> int:
        return len(self._events)

    def assign_sequences(self) -> None:
        for index, event in enumerate(self._events, start=1):
            object.__setattr__(event, "sequence", index)
