"""Read schedule."""

from __future__ import annotations

from custom_components.mhi_heatpump.api.registers import REGISTERS, WORD_SWAP, Group
from custom_components.mhi_heatpump.api.schedule import Schedule, per_cycle, rotation_registers


def test_rotation_covers_everything_but_live_word_swap_first() -> None:
    rotation = rotation_registers()
    assert rotation[0].id == WORD_SWAP
    assert {r.id for r in rotation} | {r.id for r in REGISTERS if r.group is Group.LIVE} == {r.id for r in REGISTERS}
    assert len({r.id for r in rotation}) == len(rotation)


def test_default_cycle_fits_45_s_at_2_s_per_read() -> None:
    cycle = Schedule().next_cycle()
    assert len(cycle) * 2 <= 45


def test_per_cycle() -> None:
    assert per_cycle(89, 60, 900) == 6
    assert per_cycle(93, 60, 60) == 93
    assert per_cycle(10, 60, 30) == 10
    assert per_cycle(10, 0, 600) == 1


def test_rotation_wraps_and_covers_all_within_interval() -> None:
    schedule = Schedule(60, 900)
    live = {r.id for r in schedule.live}
    seen: set[int] = set()
    for _ in range(15):
        cycle = schedule.next_cycle()
        assert {r.id for r in cycle[: len(live)]} == live
        seen.update(r.id for r in cycle[len(live) :])
    assert seen == {r.id for r in schedule.rotation}


def test_empty_rotation() -> None:
    schedule = Schedule(rotation=[], live=[])
    assert schedule.next_cycle() == []
