"""Modbus TCP transport against the fake MODBUS40M."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from custom_components.mhi_heatpump.api.decoder import Decoder
from custom_components.mhi_heatpump.api.modbus_tcp import ADDRESS_OFFSET, ModbusTcpReader, ModbusTcpTransport
from custom_components.mhi_heatpump.api.registers import BY_KEY
from custom_components.mhi_heatpump.api.schedule import Schedule
from custom_components.mhi_heatpump.api.transport import TransportError

from ..fake_modbus40 import FakeModbus40


@pytest.fixture
async def fake(socket_enabled: None) -> AsyncIterator[FakeModbus40]:
    device = FakeModbus40()
    await device.start()
    yield device
    await device.stop()


async def test_reads_a_cycle(fake: FakeModbus40) -> None:
    transport = ModbusTcpTransport(ModbusTcpReader("127.0.0.1", fake.port), Schedule(60, 60))
    await transport.async_start()
    regs = await transport.async_poll()
    await transport.async_stop()
    decoder = Decoder(transport.cache.registers())
    assert decoder.value("outdoor_temperature") == 4.5
    assert decoder.value("compressor_starts") == 21990
    assert regs[44070] == 0
    assert transport.cache.last_update is not None
    # one request per register, never a write
    assert all(function == 3 for function, _a, _c in fake.requests)
    assert fake.rejected == []
    assert all(count == BY_KEY_COUNT.get(address, 1) for _f, address, count in fake.requests)


BY_KEY_COUNT = {r.id: r.words for r in BY_KEY.values()}


async def test_unreadable_register_is_none_and_retried(fake: FakeModbus40) -> None:
    fake.regs.pop(40013)
    transport = ModbusTcpTransport(ModbusTcpReader("127.0.0.1", fake.port), Schedule(60, 900))
    regs = await transport.async_poll([BY_KEY["hot_water_top"], BY_KEY["outdoor_temperature"]])
    assert regs[40013] is None and regs[40004] == 45
    assert transport.unreadable == {40013}
    fake.regs[40013] = 400
    await transport.async_poll([BY_KEY["hot_water_top"]])
    assert transport.unreadable == set()
    assert transport.cache.registers()[40013] == 400
    await transport.async_stop()


async def test_address_offset(fake: FakeModbus40) -> None:
    fake.offset = 40001
    reader = ModbusTcpReader("127.0.0.1", fake.port, address_mode=ADDRESS_OFFSET)
    assert await reader.read(40004) == [45]
    await reader.close()


async def test_connection_refused(socket_enabled: None) -> None:
    transport = ModbusTcpTransport(ModbusTcpReader("127.0.0.1", 1, timeout=1), Schedule())
    with pytest.raises(TransportError):
        await transport.async_poll()
    assert transport.cache.last_update is None


async def test_partial_cycle_kept_on_disconnect(fake: FakeModbus40) -> None:
    reader = ModbusTcpReader("127.0.0.1", fake.port, timeout=1)
    transport = ModbusTcpTransport(reader, Schedule())
    original = reader.read

    async def failing(address: int, count: int = 1) -> list[int] | None:
        if address == 40013:
            raise TransportError("gone")
        return await original(address, count)

    reader.read = failing  # type: ignore[method-assign]
    with pytest.raises(TransportError):
        await transport.async_poll([BY_KEY["outdoor_temperature"], BY_KEY["hot_water_top"]])
    assert transport.cache.registers()[40004] == 45
    await transport.async_stop()


def test_bad_address_mode() -> None:
    with pytest.raises(ValueError, match="address mode"):
        ModbusTcpReader("127.0.0.1", address_mode="nope")
