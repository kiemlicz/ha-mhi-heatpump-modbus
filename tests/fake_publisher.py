"""Fake MQTT bridge: publishes the scan fixture like the RouterOS script does, with drifting values.

Each cycle: <topic>/live with the live registers and <topic>/slow with the next slice of the rotation.
Run (dev environment): python -m tests.fake_publisher --broker mosquitto --interval 10
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib

from custom_components.mhi_heatpump.api.mqtt import build_payload
from custom_components.mhi_heatpump.api.registers import Register
from custom_components.mhi_heatpump.api.schedule import Schedule

from .fake_modbus40 import FakeModbus40


def messages(fake: FakeModbus40, schedule: Schedule) -> list[tuple[str, str]]:
    """(group, payload) for one cycle."""
    cycle = schedule.next_cycle()
    live, rotation = cycle[: len(schedule.live)], cycle[len(schedule.live) :]

    def regs(registers: list[Register]) -> dict[int, int | None]:
        out: dict[int, int | None] = {}
        for r in registers:
            words = fake.words(r.id, r.words)
            for i, address in enumerate(r.addresses):
                out[address] = words[i] if words else None
        return out

    return [("live", build_payload("live", regs(live))), ("slow", build_payload("slow", regs(rotation)))]


async def run(broker: str, port: int, topic: str, interval: float) -> None:
    import paho.mqtt.client as mqtt  # in the Home Assistant image

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="mhi-heatpump-fake")
    client.connect(broker, port)
    client.loop_start()
    fake = FakeModbus40()
    drift = asyncio.create_task(fake.drift(interval))
    # the whole rotation comes round in about 15 cycles, like the default schedule
    schedule = Schedule(interval, interval * 15)
    print(f"publishing to {topic}/live and {topic}/slow every {interval} s", flush=True)
    try:
        while True:
            for group, payload in messages(fake, schedule):
                client.publish(f"{topic}/{group}", payload)
            await asyncio.sleep(interval)
    finally:
        drift.cancel()
        client.loop_stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--broker", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--topic", default="heatpump/modbus")
    parser.add_argument("--interval", type=float, default=60)
    args = parser.parse_args()
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run(args.broker, args.port, args.topic, args.interval))
