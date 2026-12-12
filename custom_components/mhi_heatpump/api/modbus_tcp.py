"""Modbus TCP transport: polls a gateway (function 3 only, never writes)."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable
from typing import Final

from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from .registers import Register
from .schedule import Schedule
from .transport import RegisterCache, TransportError

_LOGGER = logging.getLogger(__name__)

ADDRESS_ID: Final = "id"  # register id is the address (40004 -> 40004)
ADDRESS_OFFSET: Final = "id-40001"  # PDU address (40004 -> 3)
ADDRESS_MODES: Final = (ADDRESS_ID, ADDRESS_OFFSET)
DEFAULT_PORT: Final = 502
DEFAULT_SLAVE: Final = 1
DEFAULT_TIMEOUT: Final = 5.0


class ModbusTcpReader:
    """Serialised holding-register reads."""

    def __init__(
        self,
        host: str,
        port: int = DEFAULT_PORT,
        slave: int = DEFAULT_SLAVE,
        address_mode: str = ADDRESS_ID,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        if address_mode not in ADDRESS_MODES:
            raise ValueError(f"unknown address mode {address_mode!r}")
        self._client = AsyncModbusTcpClient(host, port=port, timeout=timeout, retries=0, reconnect_delay=0)
        self._slave = slave
        self._offset = 40001 if address_mode == ADDRESS_OFFSET else 0
        self._lock = asyncio.Lock()

    async def close(self) -> None:
        self._client.close()

    async def _ensure_connected(self) -> None:
        if self._client.connected:
            return
        try:
            ok = await self._client.connect()
        except (OSError, ModbusException) as err:
            raise TransportError(f"cannot connect: {err}") from err
        if not ok:
            raise TransportError("cannot connect")

    async def read(self, address: int, count: int = 1) -> list[int] | None:
        """Words from address, or None if the unit rejects the request (unsupported register)."""
        async with self._lock:
            await self._ensure_connected()
            try:
                response = await self._client.read_holding_registers(
                    address - self._offset, count=count, device_id=self._slave
                )
            except ModbusException as err:
                self._client.close()
                raise TransportError(f"read {address}+{count}: {err}") from err
        if response.isError():
            return None
        words = list(response.registers)
        return words if len(words) == count else None

    async def read_register(self, register: Register) -> list[int] | None:
        return await self.read(register.id, register.words)


class ModbusTcpTransport:
    """Reads one cycle of the schedule on demand (the coordinator triggers it)."""

    polling = True

    def __init__(self, reader: ModbusTcpReader, schedule: Schedule) -> None:
        self.cache = RegisterCache()
        self._reader = reader
        self.schedule = schedule
        self.unreadable: set[int] = set()

    async def async_start(self) -> None:
        """Nothing to connect up front: the first read connects."""

    async def async_stop(self) -> None:
        await self._reader.close()

    async def async_poll(self, registers: Iterable[Register] | None = None) -> dict[int, int | None]:
        """Read the registers (default: the next cycle of the schedule) and merge them into the cache.

        A register the unit rejects is removed from the cache, so its entity goes unavailable, and is still read again
        in later rotations; a connection failure raises TransportError after merging what was read before it.
        """
        regs: dict[int, int | None] = {}
        for register in registers if registers is not None else self.schedule.next_cycle():
            try:
                words = await self._reader.read_register(register)
            except TransportError:
                if regs:
                    self.cache.merge(regs)
                raise
            if words is None:
                if register.id not in self.unreadable:
                    _LOGGER.debug("Register %s (%s) cannot be read", register.id, register.key)
                self.unreadable.add(register.id)
                regs.update(dict.fromkeys(register.addresses))
            else:
                self.unreadable.discard(register.id)
                regs.update(zip(register.addresses, words, strict=True))
        self.cache.merge(regs)
        return regs
