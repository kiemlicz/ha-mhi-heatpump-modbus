"""MODBUS40M register map of the RC-HY40 (NIBE SMO 40 compatible).

Source: MHI document E-TC-T21004 "MODBUS40M - Parameter list", Modbus manager 1.0.9, database 8310 (model "SMO40").
Ids are the document's register ids; on the bus they are used directly as holding register addresses (function 3).
Only registers confirmed to answer on an RC-HY40 are listed; 44033 (compressor size) and 49239 (EB101 installed)
never read and are left out.

The MODBUS40M answers one register per request (two words for 32-bit values), about 2 s each on an RS-485 bridge.
Multi-register reads do return data, but only the first value is right: the following words belong to other registers.
So the live group is kept small; everything else is read in rotation (see schedule.py).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Final

DOCUMENT: Final = "E-TC-T21004"
DATABASE: Final = 8310


class Kind(StrEnum):
    """Size and sign of a register value."""

    U8 = "u8"
    S8 = "s8"
    U16 = "u16"
    S16 = "s16"
    U32 = "u32"
    S32 = "s32"

    @property
    def words(self) -> int:
        return 2 if self in (Kind.U32, Kind.S32) else 1

    @property
    def signed(self) -> bool:
        return self in (Kind.S8, Kind.S16, Kind.S32)


class Group(StrEnum):
    """How often a register is read."""

    LIVE = "live"  # every cycle (default 60 s)
    SLOW = "slow"  # in rotation, a few registers per cycle
    INFO = "info"  # installation data and versions, in rotation too


@dataclass(frozen=True, slots=True)
class Register:
    id: int
    key: str
    kind: Kind
    factor: int = 1
    group: Group = Group.LIVE
    options: Mapping[int, str] | None = None

    @property
    def words(self) -> int:
        return self.kind.words

    @property
    def addresses(self) -> tuple[int, ...]:
        """Every 16-bit address the value occupies."""
        return tuple(range(self.id, self.id + self.words))


def _enum(**options: int) -> Mapping[int, str]:
    return MappingProxyType({value: name for name, value in options.items()})


PRIORITY: Final = _enum(off=10, hot_water=20, heating=30, pool=40, transfer=50, cooling=60)
ASSIGNMENT: Final = _enum(off=0, heating=1, hot_water=2, pool=3, pool_2=4, external=5)
DEFROST: Final = _enum(no=0, active=1, passive=2)
SHUNT_ADDITION: Final = _enum(off=10, running=20, passive=30)
HW_COMFORT_SHUNT: Final = _enum(off=10, open=20, closed=30)
OPERATING_MODE: Final = _enum(auto=0, manual=1, addition_only=2)
HOT_WATER_MODE: Final = _enum(economy=0, normal=1, luxury=2, smart=4)
TEMPORARY_LUX: Final = _enum(off=0, hours_3=1, hours_6=2, hours_12=3, one_time=4)
PUMP_MODE: Final = _enum(intermittent=10, continuous=20, economy=30, auto=40)

U8, S8, U16, S16, U32, S32 = Kind.U8, Kind.S8, Kind.U16, Kind.S16, Kind.U32, Kind.S32
LIVE, SLOW, INFO = Group.LIVE, Group.SLOW, Group.INFO

WORD_SWAP: Final = 48852

REGISTERS: Final[tuple[Register, ...]] = (
    # temperatures around the house
    Register(40004, "outdoor_temperature", S16, 10),  # BT1
    Register(40067, "outdoor_temperature_average", S16, 10, group=SLOW),  # BT1, controller filter (47377 h)
    Register(40185, "outdoor_temperature_average_1h", S16, 10, group=SLOW),
    Register(42100, "outdoor_temperature_average_24h", S16, 10, group=SLOW),
    Register(40013, "hot_water_top", S16, 10),  # BT7
    Register(40014, "hot_water_charging", S16, 10, group=SLOW),  # BT6
    Register(40071, "external_supply", S16, 10),  # BT25
    Register(40152, "external_return", S16, 10),  # BT71
    Register(40121, "addition_supply", S16, 10, group=SLOW),  # BT63
    Register(43009, "calculated_supply", S16, 10, group=SLOW),  # climate system 1
    Register(40012, "return_temperature", S16, 10, group=SLOW),  # EB101-EP14-BT3, often not fitted
    Register(40033, "room_temperature", S16, 10, group=SLOW),  # BT50
    Register(40195, "room_temperature_average", S16, 10, group=SLOW),
    Register(40070, "boiler_temperature", S16, 10, group=SLOW),  # BT52
    Register(40072, "flow", S16, 10, group=SLOW),  # BF1, l/min
    Register(40147, "hw_comfort_supply", S16, 10, group=SLOW),  # BT70
    Register(40625, "hw_comfort_return", S16, 10, group=SLOW),  # BT82
    Register(40626, "hw_comfort_tank", S16, 10, group=SLOW),  # BT83
    # controller state
    Register(43005, "degree_minutes", S16, 10),
    Register(43086, "priority", U8, options=PRIORITY),
    Register(44230, "compressor_assignment", U8, group=SLOW, options=ASSIGNMENT),
    Register(43013, "freeze_protection", U8, group=SLOW),
    Register(43189, "supply_pump", U8, group=SLOW),  # GP10
    Register(43084, "addition_power", S16, 100),  # kW
    Register(43091, "addition_steps", U8, group=SLOW),
    Register(44483, "extra_addition", U8, group=SLOW),
    Register(43097, "shunt_addition", U8, group=SLOW, options=SHUNT_ADDITION),
    Register(43555, "hw_comfort_shunt", U8, group=SLOW, options=HW_COMFORT_SHUNT),
    Register(43556, "hw_comfort_addition", U8, group=SLOW),
    Register(43514, "base_relays", U8, group=SLOW),
    Register(45001, "alarm", S16),
    Register(48206, "silent_mode", U8, group=SLOW),
    # outdoor unit (EB101) and refrigerant circuit
    Register(44457, "compressor_running", U8),
    Register(44701, "compressor_frequency", S16, 10),
    Register(44775, "compressor_frequency_calculated", U8, group=SLOW),
    Register(40782, "compressor_frequency_desired", U8, group=SLOW),
    Register(44706, "calculated_heat_output", U8),  # kW, 1 kW resolution
    Register(44699, "high_pressure", S16, 10, group=SLOW),
    Register(44700, "low_pressure", S16, 10, group=SLOW),
    Register(44055, "condenser_return", S16, 10),  # BT3
    Register(44058, "condenser_out", S16, 10),  # BT12
    Register(44059, "hot_gas", S16, 10, group=SLOW),  # BT14
    Register(44060, "liquid_line", S16, 10, group=SLOW),  # BT15
    Register(44061, "suction", S16, 10, group=SLOW),  # BT17
    Register(44362, "outdoor_unit_temperature", S16, 10, group=SLOW),  # BT28
    Register(44363, "evaporator", S16, 10, group=SLOW),  # BT16
    Register(44977, "evaporator_2", S16, 10, group=SLOW),  # BT16-2
    Register(44978, "inverter_temperature", S16, 10, group=SLOW),
    Register(44979, "fan_speed_step", U8, group=SLOW),
    Register(44866, "outdoor_unit_current", S16, 10),  # unit not documented, assumed A; live for the power estimate
    Register(44396, "charge_pump_speed", U8),  # GP12, %
    Register(44703, "defrost", U8, options=DEFROST),
    Register(44702, "protection_status", U16, group=SLOW),
    Register(44867, "hz_down_mode", U8, group=SLOW),
    Register(44065, "compressor_time_to_start", U8, group=SLOW),  # min
    Register(44075, "outdoor_unit_alarm", U16, group=SLOW),
    # counters
    Register(44069, "compressor_starts", U32, group=SLOW),
    Register(44071, "compressor_operating_time", U32, group=SLOW),  # h
    Register(44073, "compressor_operating_time_hot_water", U32, group=SLOW),  # h
    Register(43081, "addition_operating_time", S32, 10, group=SLOW),  # h
    Register(43239, "addition_operating_time_hot_water", S32, 10, group=SLOW),  # h
    Register(40755, "external_hw_addition_operating_time", S32, 10, group=SLOW),  # h
    # accessories (read as 0 when absent)
    Register(40083, "current_l1", U32, 10, group=SLOW),  # BE1
    Register(40081, "current_l2", U32, 10, group=SLOW),  # BE2
    Register(40079, "current_l3", U32, 10, group=SLOW),  # BE3
    Register(40997, "external_energy_meter_1", U32, 100, group=SLOW),  # kWh
    Register(40995, "external_energy_meter_2", U32, 100, group=SLOW),  # kWh
    Register(44874, "sg_ready_state", U8, group=SLOW),
    Register(44878, "sg_ready_input_a", U8, group=SLOW),
    Register(44879, "sg_ready_input_b", U8, group=SLOW),
    # settings
    Register(47137, "operating_mode", U8, group=SLOW, options=OPERATING_MODE),
    Register(47007, "heat_curve", S8, group=SLOW),
    Register(47011, "heat_curve_offset", S8, group=SLOW),
    Register(47015, "min_supply", S16, 10, group=SLOW),
    Register(47019, "max_supply", S16, 10, group=SLOW),
    Register(47041, "hot_water_mode", S8, group=SLOW, options=HOT_WATER_MODE),
    Register(47043, "hw_start_luxury", S16, 10, group=SLOW),
    Register(47044, "hw_start_normal", S16, 10, group=SLOW),
    Register(47045, "hw_start_economy", S16, 10, group=SLOW),
    Register(47046, "hw_stop_periodic", S16, 10, group=SLOW),
    Register(47047, "hw_stop_luxury", S16, 10, group=SLOW),
    Register(47048, "hw_stop_normal", S16, 10, group=SLOW),
    Register(47049, "hw_stop_economy", S16, 10, group=SLOW),
    Register(48132, "temporary_lux", S8, group=SLOW, options=TEMPORARY_LUX),
    Register(47375, "stop_temperature_heating", S16, 10, group=SLOW),
    Register(47376, "stop_temperature_addition", S16, 10, group=SLOW),
    Register(47370, "allow_addition", U8, group=SLOW),
    Register(47371, "allow_heating", U8, group=SLOW),
    Register(47387, "hot_water_production", U8, group=SLOW),
    Register(48043, "holiday", U8, group=SLOW),
    Register(47206, "dm_start_heating", S16, group=SLOW),
    Register(48072, "dm_diff_start_addition", S16, group=SLOW),
    Register(47138, "heat_medium_pump_mode", U8, group=SLOW, options=PUMP_MODE),
    Register(47377, "outdoor_filter_time", U8, group=SLOW),  # h
    # installation
    Register(47300, "dimensioning_outdoor_temperature", S16, 10, group=INFO),
    Register(47301, "delta_t_at_dot", S16, 10, group=INFO),
    Register(47214, "fuse", U16, group=INFO),  # A
    Register(41772, "alarm_condenser_in", S16, 10, group=INFO),
    Register(41773, "alarm_condenser_out", S16, 10, group=INFO),
    Register(43001, "software_version", U16, group=INFO),
    Register(44014, "outdoor_unit_version", U16, group=INFO),
    Register(44331, "software_release", U8, group=INFO),
    Register(44032, "outdoor_unit_type", U8, group=INFO),
    Register(WORD_SWAP, "word_swap", U8, group=INFO),  # 1: 32-bit values low word first
)

BY_ID: Final[Mapping[int, Register]] = MappingProxyType({r.id: r for r in REGISTERS})
BY_KEY: Final[Mapping[str, Register]] = MappingProxyType({r.key: r for r in REGISTERS})


def in_group(group: Group) -> tuple[Register, ...]:
    return tuple(r for r in REGISTERS if r.group is group)
