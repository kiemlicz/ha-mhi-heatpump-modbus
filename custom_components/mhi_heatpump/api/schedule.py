"""Read schedule: the live group every cycle, plus the next few registers of a rotation over all the others.

On an RS-485 bridge a read costs ~2 s, so 16 live registers and 6 from the rotation take ~44 s,
and the whole rotation (88 slow and info registers) comes round in 15 cycles.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import Final

from .registers import BY_ID, REGISTERS, WORD_SWAP, Group, Register

DEFAULT_LIVE_INTERVAL: Final = 60
DEFAULT_ROTATION_INTERVAL: Final = 900


def rotation_registers() -> tuple[Register, ...]:
    """Slow and info registers; word swap first, it is needed to decode 32-bit values."""
    rest = [r for r in REGISTERS if r.group is not Group.LIVE and r.id != WORD_SWAP]
    return (BY_ID[WORD_SWAP], *rest)


def per_cycle(rotation: int, live_interval: float, rotation_interval: float) -> int:
    """Registers of the rotation to read each cycle so it comes round within rotation_interval."""
    cycles = max(1, int(rotation_interval // max(live_interval, 1)))
    return max(1, math.ceil(rotation / cycles))


class Schedule:
    def __init__(
        self,
        live_interval: float = DEFAULT_LIVE_INTERVAL,
        rotation_interval: float = DEFAULT_ROTATION_INTERVAL,
        live: Iterable[Register] | None = None,
        rotation: Sequence[Register] | None = None,
    ) -> None:
        self.live = tuple(live if live is not None else (r for r in REGISTERS if r.group is Group.LIVE))
        self.rotation = tuple(rotation if rotation is not None else rotation_registers())
        self.per_cycle = min(len(self.rotation), per_cycle(len(self.rotation), live_interval, rotation_interval))
        self._pos = 0

    def next_cycle(self) -> list[Register]:
        """Live registers, then the next slice of the rotation (wrapping around)."""
        n = len(self.rotation)
        part = [self.rotation[(self._pos + i) % n] for i in range(self.per_cycle)] if n else []
        self._pos = (self._pos + self.per_cycle) % n if n else 0
        return [*self.live, *part]
