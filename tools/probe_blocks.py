"""Check whether a gateway's multi-register reads can be trusted, and time single reads (read-only: function 3).

Usage:
    uv run python -m tools.probe_blocks 192.0.2.10 [--port 502] [--slave 1] [--address-mode id] [--group live]

Reads every register of the chosen groups one at a time, then reads contiguous runs of them as one request
and compares word by word. On an RC-HY40 with MODBUS40M a block read returns the first value right and
the rest from other registers, so the integration and the RouterOS script read one register per request.
Do not run it while another poller uses the same RS-485 bus: requests collide.
"""

from __future__ import annotations

import argparse
import asyncio
import time

from custom_components.mhi_heatpump.api.modbus_tcp import ADDRESS_ID, ADDRESS_MODES, ModbusTcpReader
from custom_components.mhi_heatpump.api.registers import REGISTERS, Group


def runs(addresses: list[int], max_count: int) -> list[tuple[int, int]]:
    """Contiguous runs (start, count) of at least two addresses."""
    result: list[tuple[int, int]] = []
    start = prev = None
    for a in [*sorted(addresses), None]:
        if a is not None and prev is not None and a == prev + 1 and start is not None and a - start < max_count:
            prev = a
            continue
        if start is not None and prev is not None and prev > start:
            result.append((start, prev - start + 1))
        start = prev = a
    return result


async def main(args: argparse.Namespace) -> None:
    reader = ModbusTcpReader(args.host, args.port, args.slave, args.address_mode, args.timeout)
    groups = {Group(g) for g in args.group} if args.group else {Group.LIVE}
    registers = [r for r in REGISTERS if r.group in groups]
    single: dict[int, int | None] = {}
    times: list[float] = []
    try:
        for r in registers:
            started = time.monotonic()
            words = await reader.read_register(r)
            times.append(time.monotonic() - started)
            print(f"  {r.id} {r.key:<40} {words}", flush=True)
            for i, a in enumerate(r.addresses):
                single[a] = words[i] if words else None
        print(f"\n{len(times)} single reads, {sum(times):.1f} s, {sum(times) / max(len(times), 1):.2f} s each\n")
        consistent = inconsistent = 0
        for start, count in runs([a for a, w in single.items() if w is not None], args.max_count):
            words = await reader.read(start, count)
            expected = [single[a] for a in range(start, start + count)]
            if words is None:
                verdict = "rejected"
            elif words == expected:
                verdict = "same"
                consistent += 1
            else:
                verdict = f"DIFFERENT: block {words} vs single {expected}"
                inconsistent += 1
            print(f"  {start}+{count}: {verdict}", flush=True)
    finally:
        await reader.close()
    print(f"\nblocks matching single reads: {consistent}, differing: {inconsistent}")
    if inconsistent:
        print("Block reads are not trustworthy on this gateway: read one register per request.")
    print("Values change between reads, so an occasional difference in a fast-moving value is not conclusive.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("host")
    parser.add_argument("--port", type=int, default=502)
    parser.add_argument("--slave", type=int, default=1)
    parser.add_argument("--address-mode", choices=ADDRESS_MODES, default=ADDRESS_ID)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--group", action="append", choices=[g.value for g in Group])
    parser.add_argument("--max-count", type=int, default=16)
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(main(parse_args()))
