from __future__ import annotations

import asyncio
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Awaitable


class EventBusError(Exception):
    pass


class HandlerNotFoundError(EventBusError):
    def __init__(self, event_type: str) -> None:
        super().__init__(f"no handler registered for event: {event_type!r}")


Handler = Callable[["Event"], Awaitable[Any]]
Middleware = Callable[["Event", Handler], Awaitable[Any]]


@dataclass(frozen=True)
class Event:
    event_type: str
    payload: dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)

    @property
    def age_seconds(self) -> float:
        return round(time.time() - self.created_at, 4)


@dataclass(frozen=True)
class Subscription:
    event_type: str
    handler: Handler
    priority: int = 0

    @property
    def order_key(self) -> tuple[int, str]:
        return (-self.priority, repr(self.handler))


class AsyncEventBus:
    def __init__(self, middleware: list[Middleware] | None = None) -> None:
        self._subs: dict[str, list[Subscription]] = defaultdict(list)
        self._middleware: list[Middleware] = list(middleware or [])
        self._history: list[tuple[str, int]] = []

    @property
    def event_types(self) -> tuple[str, ...]:
        return tuple(sorted(self._subs))

    def subscribe(self, event_type: str, handler: Handler,
                  priority: int = 0) -> Subscription:
        sub = Subscription(event_type=event_type, handler=handler,
                           priority=priority)
        self._subs[event_type].append(sub)
        self._subs[event_type].sort(key=lambda s: s.order_key)
        return sub

    def unsubscribe(self, event_type: str, handler: Handler) -> bool:
        before = len(self._subs[event_type])
        self._subs[event_type] = [
            s for s in self._subs[event_type] if s.handler is not handler
        ]
        removed = len(self._subs[event_type]) < before
        if not self._subs[event_type]:
            self._subs.pop(event_type, None)
        return removed

    @property
    def history(self) -> tuple[tuple[str, int], ...]:
        return tuple(self._history)

    async def publish(self, event: Event) -> list[Any]:
        subs = self._subs.get(event.event_type)
        if not subs:
            raise HandlerNotFoundError(event.event_type)
        results: list[Any] = []
        for sub in subs:
            chain: Handler = self._ensure_async(sub.handler)
            for mw in reversed(self._middleware):
                chain = self._wrap(mw, chain)
            results.append(await chain(event))
        self._history.append((event.event_type, len(results)))
        return results

    @staticmethod
    def _ensure_async(handler: Handler) -> Handler:
        if asyncio.iscoroutinefunction(handler):
            return handler

        async def as_async(event: Event) -> Any:
            return handler(event)
        return as_async

    @staticmethod
    def _wrap(mw: Middleware, handler: Handler) -> Handler:
        async def wrapped(event: Event) -> Any:
            return await mw(event, handler)
        return wrapped

    async def publish_quiet(self, event: Event) -> list[Any]:
        try:
            return await self.publish(event)
        except HandlerNotFoundError:
            return []

    def subscription_count(self, event_type: str) -> int:
        return len(self._subs.get(event_type, []))


def logging_middleware(logger: Callable[[str], None]) -> Middleware:
    async def mw(event: Event, handler: Handler) -> Any:
        logger(f"-> {event.event_type}")
        result = await handler(event)
        logger(f"<- {event.event_type}")
        return result
    return mw


def retry_middleware(max_attempts: int = 2,
                     delay: float = 0.01) -> Middleware:
    async def mw(event: Event, handler: Handler) -> Any:
        last: BaseException | None = None
        for attempt in range(max_attempts):
            try:
                return await handler(event)
            except Exception as exc:
                last = exc
                if attempt < max_attempts - 1:
                    await asyncio.sleep(delay)
        raise last
    return mw
