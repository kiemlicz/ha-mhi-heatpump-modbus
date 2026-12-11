"""The dev fakes produce what the integration expects."""

from __future__ import annotations

import contextlib

from custom_components.mhi_heatpump.api.decoder import Decoder
from custom_components.mhi_heatpump.api.mqtt import parse_payload
from custom_components.mhi_heatpump.api.schedule import Schedule

from .fake_modbus40 import FakeModbus40
from .fake_publisher import messages


def test_publisher_messages_cover_everything() -> None:
    fake = FakeModbus40()
    schedule = Schedule(60, 900)
    regs: dict[int, int | None] = {}
    for _ in range(15):
        for group, payload in messages(fake, schedule):
            message = parse_payload(payload)
            assert message.group == group
            regs.update(message.regs)
    values = Decoder(regs).values()
    assert values["outdoor_temperature"] == 4.5
    assert values["compressor_starts"] == 21990
    assert values["software_version"] == 9728


async def test_drift_keeps_values_valid(monkeypatch) -> None:
    import asyncio

    fake = FakeModbus40()
    sleeps = 0

    async def fast_sleep(_seconds: float) -> None:
        nonlocal sleeps
        sleeps += 1
        if sleeps > 20:
            raise asyncio.CancelledError

    monkeypatch.setattr(asyncio, "sleep", fast_sleep)
    with contextlib.suppress(asyncio.CancelledError):
        await fake.drift()
    values = Decoder(fake.regs).values()
    assert -10 < values["outdoor_temperature"] < 20
    assert values["compressor_starts"] >= 21990
