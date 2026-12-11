"""Transport interface: a source of raw register words."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Protocol

type Listener = Callable[[], None]


class TransportError(Exception):
    """The source cannot be reached (connection, timeout); not an unsupported register."""


class Transport(Protocol):
    last_update: datetime | None

    async def async_start(self) -> None: ...

    async def async_stop(self) -> None: ...

    def registers(self) -> Mapping[int, int | None]: ...

    def add_listener(self, listener: Listener) -> Callable[[], None]: ...


class RegisterCache:
    """Raw words merged from updates; a None word clears the register. Base of both transports."""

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
