"""Transport interface: a source of raw register words."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Protocol

type Listener = Callable[[], None]


class TransportError(Exception):
    """The source cannot be reached (connection, timeout); not an unsupported register."""


class RegisterCache:
    """Raw words merged from updates; a None word clears the register. Each transport owns one."""

    def __init__(self) -> None:
        self._regs: dict[int, int | None] = {}
        self._listeners: list[Listener] = []
        self.last_update: datetime | None = None

    def registers(self) -> Mapping[int, int | None]:
        return self._regs

    def add_listener(self, listener: Listener) -> Callable[[], None]:
        self._listeners.append(listener)

        def remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return remove

    def merge(self, regs: Mapping[int, int | None], now: datetime | None = None) -> None:
        for address, word in regs.items():
            if word is None:
                self._regs.pop(address, None)
            else:
                self._regs[address] = word
        self.last_update = now or datetime.now(UTC)
        for listener in list(self._listeners):
            listener()


class Transport(Protocol):
    """A source of raw words: fills its cache, by push (MQTT) or when polled (Modbus TCP)."""

    cache: RegisterCache
    polling: bool  # True: the coordinator calls async_poll on its interval

    async def async_start(self) -> None: ...

    async def async_stop(self) -> None: ...

    async def async_poll(self) -> object:
        """Read one cycle into the cache; push transports do nothing."""
        ...
