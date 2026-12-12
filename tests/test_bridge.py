"""The RouterOS reference script reads exactly what the register map and schedule define."""

from __future__ import annotations

import re
from pathlib import Path

from custom_components.mhi_heatpump.api.registers import REGISTERS, Group
from custom_components.mhi_heatpump.api.schedule import Schedule, rotation_registers

SCRIPT = Path(__file__).parent.parent / "bridges" / "routeros" / "mhi-heatpump-poll.rsc"


def array(name: str) -> list[int]:
    match = re.search(rf"^:local {name} \{{([0-9;]+)\}}$", SCRIPT.read_text(), re.MULTILINE)
    assert match, name
    return [int(x) for x in match.group(1).split(";")]


def setting(name: str) -> str:
    match = re.search(rf"^:local {name} (.+)$", SCRIPT.read_text(), re.MULTILINE)
    assert match, name
    return match.group(1)


def test_live_matches_register_map() -> None:
    assert array("live") == [r.id for r in REGISTERS if r.group is Group.LIVE]


def test_rotation_matches_schedule() -> None:
    assert array("rotation") == [r.id for r in rotation_registers()]


def test_wide_registers() -> None:
    assert set(array("wide")) == {r.id for r in REGISTERS if r.words == 2}


def test_defaults_match_integration_schedule() -> None:
    assert int(setting("perRun")) == Schedule(60, 900).per_cycle
    assert setting("interval") == "1"  # minutes, matches the 60 s live interval
    assert setting("dryRun") == "false"
    assert setting("baseTopic") == '"heatpump/modbus"'


def test_never_writes() -> None:
    text = SCRIPT.read_text()
    assert set(re.findall(r"function=(\d+)", text)) == {"3"}


def test_no_globals() -> None:
    """Scheduler runs start with empty globals on RouterOS 7.25, so state must not live in them."""
    assert ":global" not in SCRIPT.read_text()
