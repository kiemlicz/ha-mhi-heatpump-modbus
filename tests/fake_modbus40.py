"""Fake MODBUS40M behind a Modbus TCP gateway, serving the scan fixture.

Like the real accessory: one register per request (two words for 32-bit values), unknown registers answer
with exception 2 (illegal data address). Only function 3 is served; any other function is recorded in `rejected`
and answered with exception 1, so tests can prove nothing is written.

Run standalone (dev environment): python -m tests.fake_modbus40 --port 5020 [--drift]
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import random
import struct
from pathlib import Path

from custom_components.mhi_heatpump.api.registers import REGISTERS

FIXTURE = Path(__file__).parent / "fixtures" / "rc_hy40_scan.json"


def load_fixture() -> dict[int, int | None]:
    data = json.loads(FIXTURE.read_text())
    return {int(k): v for k, v in data["regs"].items()}


# 32-bit registers: a request for them must be for two words
WIDE = {r.id for r in REGISTERS if r.words == 2}


class FakeModbus40:
    def __init__(self, regs: dict[int, int | None] | None = None, offset: int = 0, delay: float = 0.0) -> None:
        self.regs = load_fixture() if regs is None else regs
        self.offset = offset  # 40001 to emulate a gateway using PDU addresses
        self.delay = delay
        self.requests: list[tuple[int, int, int]] = []  # (function, address, count)
        self.rejected: list[int] = []
        self.port = 0
        self._server: asyncio.Server | None = None
        self._writers: set[asyncio.StreamWriter] = set()

    async def start(self, host: str = "127.0.0.1", port: int = 0) -> None:
        self._server = await asyncio.start_server(self._handle, host, port)
        self.port = self._server.sockets[0].getsockname()[1]

    async def stop(self) -> None:
        if self._server:
            self._server.close()
            for writer in list(self._writers):
                writer.close()
            await self._server.wait_closed()

    def words(self, register: int, count: int) -> list[int] | None:
        """Words for a request, or None (exception) like the real unit."""
        expected = 2 if register in WIDE else 1
        if count != expected:
            # the real unit sometimes answers with wrong words instead; rejecting is the safe fake
            return None
        values = [self.regs.get(register + i) for i in range(count)]
        if any(v is None for v in values):
            return None
        return [int(v) for v in values if v is not None]

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._writers.add(writer)
        try:
            while True:
                header = await reader.readexactly(7)
                tid, _pid, length, unit = struct.unpack(">HHHB", header)
                pdu = await reader.readexactly(length - 1)
                function = pdu[0]
                if function != 3:
                    self.rejected.append(function)
                    self.requests.append((function, 0, 0))
                    writer.write(_frame(tid, unit, bytes([function | 0x80, 1])))
                    await writer.drain()
                    continue
                address, count = struct.unpack(">HH", pdu[1:5])
                self.requests.append((function, address + self.offset, count))
                if self.delay:
                    await asyncio.sleep(self.delay)
                words = self.words(address + self.offset, count)
                body = bytes([131, 2]) if words is None else bytes([3, 2 * count]) + struct.pack(f">{count}H", *words)
                writer.write(_frame(tid, unit, body))
                await writer.drain()
        except asyncio.IncompleteReadError, ConnectionError:
            pass
        finally:
            self._writers.discard(writer)
            writer.close()

    async def drift(self, period: float = 10.0) -> None:
        """Wobble temperatures and keep counters growing, so history in the dev environment looks alive."""
        base = dict(self.regs)
        temps = [40004, 40013, 40014, 40071, 40152, 40121, 44055, 44058, 44059, 44060, 44061, 44362, 44363, 44978]
        while True:
            await asyncio.sleep(period)
            for reg in temps:
                value = base.get(reg)
                if value is None or value == 0x8000:
                    continue
                signed = value - 0x10000 if value & 0x8000 else value
                self.regs[reg] = (signed + random.randint(-8, 8)) & 0xFFFF
            self.regs[44701] = random.choice([0, 380, 420, 470, 520])
            self.regs[44457] = 1 if self.regs[44701] else 0
            self.regs[44706] = random.randint(3, 7) if self.regs[44701] else 0
            if random.random() < 0.05 and self.regs[44457]:
                self.regs[44069] = (self.regs.get(44069) or 0) + 1


def _frame(tid: int, unit: int, body: bytes) -> bytes:
    return struct.pack(">HHHB", tid, 0, len(body) + 1, unit) + body


async def _main(port: int, drift: bool) -> None:
    fake = FakeModbus40()
    await fake.start("0.0.0.0", port)
    print(f"fake MODBUS40M on port {fake.port}", flush=True)
    if drift:
        await fake.drift()
    else:
        await asyncio.Event().wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5020)
    parser.add_argument("--drift", action="store_true")
    args = parser.parse_args()
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(_main(args.port, args.drift))
