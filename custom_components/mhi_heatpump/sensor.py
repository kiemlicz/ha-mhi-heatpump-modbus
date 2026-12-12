"""Sensors: registers, derived values, heat energy and COP estimates."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfPressure,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api.registers import BY_KEY
from .const import CONF_ENERGY_SENSOR, CONF_POWER_SENSOR, COP_MIN_POWER_W, ESTIMATE_VOLTAGE
from .coordinator import HeatPumpData, MhiConfigEntry
from .entity import MhiEntity, MhiEntityDescription, add_when_present, has, has_any

PARALLEL_UPDATES = 0

DEGREE_MINUTES = "DM"
DIAGNOSTIC = EntityCategory.DIAGNOSTIC
MEASUREMENT = SensorStateClass.MEASUREMENT
TOTAL_INCREASING = SensorStateClass.TOTAL_INCREASING

type ValueFn = Callable[[HeatPumpData], Any]


@dataclass(frozen=True, kw_only=True)
class MhiSensorDescription(MhiEntityDescription, SensorEntityDescription):
    value: ValueFn | None = None  # default: the register value (enum registers: the option name)
    attributes: Callable[[HeatPumpData], dict[str, Any]] | None = None
    unknown_when_none: bool = False  # no value yet is "unknown", not unavailable


def temperature(key: str, *, setting: bool = False, **kwargs: Any) -> MhiSensorDescription:
    base: dict[str, Any] = {
        "device_class": SensorDeviceClass.TEMPERATURE,
        "native_unit_of_measurement": UnitOfTemperature.CELSIUS,
        "state_class": None if setting else MEASUREMENT,
        "entity_category": DIAGNOSTIC if setting else None,
    }
    return MhiSensorDescription(key=key, **(base | kwargs))


def delta(key: str, a: str, b: str) -> MhiSensorDescription:
    return MhiSensorDescription(
        key=key,
        device_class=SensorDeviceClass.TEMPERATURE_DELTA,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=MEASUREMENT,
        value=lambda data: data.difference(a, b),
        exists=lambda data: data.difference(a, b) is not None,
    )


def enum(key: str, **kwargs: Any) -> MhiSensorDescription:
    options = BY_KEY[key].options
    assert options is not None
    return MhiSensorDescription(
        key=key,
        device_class=SensorDeviceClass.ENUM,
        options=list(options.values()),
        value=lambda data: data.option(key),
        exists=lambda data: data.option(key) is not None,
        **kwargs,
    )


def plain(key: str, **kwargs: Any) -> MhiSensorDescription:
    return MhiSensorDescription(key=key, **kwargs)


def hours(key: str, **kwargs: Any) -> MhiSensorDescription:
    return MhiSensorDescription(
        key=key,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=TOTAL_INCREASING,
        entity_category=DIAGNOSTIC,
        **kwargs,
    )


def heat_output_attributes(_data: HeatPumpData) -> dict[str, Any]:
    return {"source": "controller estimate (register 44706), 1 kW resolution, no flow meter"}


REGISTER_SENSORS: tuple[MhiSensorDescription, ...] = (
    # around the house
    temperature("outdoor_temperature"),
    temperature("outdoor_temperature_average"),
    temperature("outdoor_temperature_average_1h"),
    temperature("outdoor_temperature_average_24h"),
    temperature("hot_water_top"),
    temperature("hot_water_charging"),
    temperature("external_supply"),
    temperature("external_return"),
    temperature("addition_supply"),
    temperature("calculated_supply"),
    temperature("return_temperature"),
    temperature("room_temperature"),
    temperature("room_temperature_average"),
    temperature("boiler_temperature"),
    temperature("hw_comfort_supply", extra=True, entity_category=DIAGNOSTIC),
    temperature("hw_comfort_return", extra=True, entity_category=DIAGNOSTIC),
    temperature("hw_comfort_tank", extra=True, entity_category=DIAGNOSTIC),
    plain(
        "flow",
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        native_unit_of_measurement=UnitOfVolumeFlowRate.LITERS_PER_MINUTE,
        state_class=MEASUREMENT,
    ),
    # controller
    plain("degree_minutes", native_unit_of_measurement=DEGREE_MINUTES, state_class=MEASUREMENT),
    enum("priority"),
    enum("compressor_assignment", entity_category=DIAGNOSTIC),
    plain(
        "addition_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=MEASUREMENT,
    ),
    plain("addition_steps", state_class=MEASUREMENT),
    enum("shunt_addition", entity_category=DIAGNOSTIC),
    enum("hw_comfort_shunt", entity_category=DIAGNOSTIC, extra=True),
    plain("base_relays", entity_category=DIAGNOSTIC, extra=True),
    plain("alarm", entity_category=DIAGNOSTIC),
    # outdoor unit and refrigerant circuit
    plain(
        "compressor_frequency",
        device_class=SensorDeviceClass.FREQUENCY,
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        state_class=MEASUREMENT,
    ),
    plain(
        "compressor_frequency_desired",
        device_class=SensorDeviceClass.FREQUENCY,
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        state_class=MEASUREMENT,
    ),
    plain(
        "compressor_frequency_calculated",
        device_class=SensorDeviceClass.FREQUENCY,
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        state_class=MEASUREMENT,
        entity_category=DIAGNOSTIC,
    ),
    plain(
        "high_pressure",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=MEASUREMENT,
    ),
    plain(
        "low_pressure",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=MEASUREMENT,
    ),
    temperature("condenser_return"),
    temperature("condenser_out"),
    temperature("hot_gas"),
    temperature("liquid_line"),
    temperature("suction"),
    temperature("outdoor_unit_temperature"),
    temperature("evaporator"),
    temperature("evaporator_2"),
    temperature("inverter_temperature", entity_category=DIAGNOSTIC),
    plain("fan_speed_step", state_class=MEASUREMENT),
    plain(
        "outdoor_unit_current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=MEASUREMENT,
    ),
    plain("charge_pump_speed", native_unit_of_measurement=PERCENTAGE, state_class=MEASUREMENT),
    enum("defrost"),
    plain("protection_status", entity_category=DIAGNOSTIC),
    plain(
        "compressor_time_to_start",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        entity_category=DIAGNOSTIC,
    ),
    plain("outdoor_unit_alarm", entity_category=DIAGNOSTIC),
    # counters
    plain("compressor_starts", state_class=TOTAL_INCREASING),
    hours("compressor_operating_time"),
    hours("compressor_operating_time_hot_water"),
    hours("addition_operating_time"),
    hours("addition_operating_time_hot_water"),
    hours("external_hw_addition_operating_time", extra=True),
    # accessories: read as 0 when not installed
    *(
        plain(
            key,
            device_class=SensorDeviceClass.CURRENT,
            native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
            state_class=MEASUREMENT,
            entity_category=DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for key in ("current_l1", "current_l2", "current_l3")
    ),
    *(
        plain(
            key,
            device_class=SensorDeviceClass.ENERGY,
            native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
            state_class=TOTAL_INCREASING,
            entity_category=DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for key in ("external_energy_meter_1", "external_energy_meter_2")
    ),
    plain("sg_ready_state", entity_category=DIAGNOSTIC, extra=True),
    # settings
    enum("operating_mode"),
    plain("heat_curve", entity_category=DIAGNOSTIC),
    plain("heat_curve_offset", entity_category=DIAGNOSTIC),
    temperature("min_supply", setting=True),
    temperature("max_supply", setting=True),
    enum("hot_water_mode"),
    *(
        temperature(key, setting=True)
        for key in (
            "hw_start_luxury",
            "hw_start_normal",
            "hw_start_economy",
            "hw_stop_periodic",
            "hw_stop_luxury",
            "hw_stop_normal",
            "hw_stop_economy",
        )
    ),
    enum("temporary_lux"),
    temperature("stop_temperature_heating", setting=True),
    temperature("stop_temperature_addition", setting=True),
    plain("dm_start_heating", native_unit_of_measurement=DEGREE_MINUTES, entity_category=DIAGNOSTIC),
    plain("dm_diff_start_addition", native_unit_of_measurement=DEGREE_MINUTES, entity_category=DIAGNOSTIC),
    enum("heat_medium_pump_mode", entity_category=DIAGNOSTIC),
    plain(
        "outdoor_filter_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        entity_category=DIAGNOSTIC,
    ),
    # installation
    temperature("dimensioning_outdoor_temperature", setting=True),
    temperature("delta_t_at_dot", setting=True, device_class=SensorDeviceClass.TEMPERATURE_DELTA),
    plain(
        "fuse",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        entity_category=DIAGNOSTIC,
    ),
    temperature("alarm_condenser_in", setting=True),
    temperature("alarm_condenser_out", setting=True),
    plain("software_version", entity_category=DIAGNOSTIC),
    plain("outdoor_unit_version", entity_category=DIAGNOSTIC),
    plain("software_release", entity_category=DIAGNOSTIC),
    plain("outdoor_unit_type", entity_category=DIAGNOSTIC),
)

DERIVED_SENSORS: tuple[MhiSensorDescription, ...] = (
    MhiSensorDescription(
        key="operating_state",
        device_class=SensorDeviceClass.ENUM,
        options=["off", "heating", "hot_water", "defrost", "standby"],
        value=lambda data: data.operating_state,
        exists=lambda data: data.operating_state is not None,
    ),
    MhiSensorDescription(
        key="heat_output",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=MEASUREMENT,
        value=lambda data: data.heat_output,
        exists=has_any("calculated_heat_output"),
        attributes=heat_output_attributes,
    ),
    delta("temperature_lift", "condenser_out", "suction"),
    delta("condenser_delta_t", "condenser_out", "condenser_return"),
    MhiSensorDescription(
        key="compressor_starts_per_hour",
        state_class=MEASUREMENT,
        entity_category=DIAGNOSTIC,
        value=lambda data: data.starts_per_hour,
        exists=has("compressor_starts"),
        unknown_when_none=True,
    ),
)

HEAT_ENERGY = MhiSensorDescription(
    key="heat_energy",
    device_class=SensorDeviceClass.ENERGY,
    native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
    state_class=TOTAL_INCREASING,
    suggested_display_precision=1,
    exists=has_any("calculated_heat_output"),
)
ELECTRIC_POWER = MhiSensorDescription(
    key="electric_power",
    device_class=SensorDeviceClass.POWER,
    native_unit_of_measurement=UnitOfPower.WATT,
    state_class=MEASUREMENT,
    value=lambda data: data.electric_power,
    exists=has("outdoor_unit_current"),
)
COP = MhiSensorDescription(
    key="cop",
    state_class=MEASUREMENT,
    suggested_display_precision=2,
    exists=has_any("calculated_heat_output"),
    attributes=heat_output_attributes,
)
COP_TODAY = MhiSensorDescription(
    key="cop_today",
    suggested_display_precision=2,
    exists=has_any("calculated_heat_output"),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: MhiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    add_when_present(entry, (*REGISTER_SENSORS, *DERIVED_SENSORS), MhiSensor, async_add_entities)
    add_when_present(entry, (HEAT_ENERGY,), HeatEnergySensor, async_add_entities)
    add_when_present(entry, (ELECTRIC_POWER,), ElectricPowerSensor, async_add_entities)
    if entry.options.get(CONF_POWER_SENSOR):
        add_when_present(entry, (COP,), CopSensor, async_add_entities)
    if entry.options.get(CONF_ENERGY_SENSOR):
        add_when_present(entry, (COP_TODAY,), DailyCopSensor, async_add_entities)


class MhiSensor(MhiEntity, SensorEntity):
    entity_description: MhiSensorDescription

    @property
    def native_value(self) -> Any:
        d = self.entity_description
        return d.value(self.data) if d.value else self.data.get(d.key)

    @property
    def available(self) -> bool:
        if self.entity_description.unknown_when_none:
            return super().available
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        d = self.entity_description
        return d.attributes(self.data) if d.attributes else None


class _Integrator:
    """Left Riemann sum of the heat output (kW) over time, in kWh; gaps longer than max_gap are skipped."""

    def __init__(self, max_gap_s: float) -> None:
        self.max_gap_s = max_gap_s
        self._last: tuple[datetime, float] | None = None

    def add(self, now: datetime, power_kw: float | None, stale: bool) -> float:
        energy = 0.0
        if self._last is not None:
            then, power = self._last
            elapsed = (now - then).total_seconds()
            if 0 < elapsed <= self.max_gap_s:
                energy = power * elapsed / 3600
        self._last = None if power_kw is None or stale else (now, power_kw)
        return energy


class HeatEnergySensor(MhiEntity, RestoreSensor):
    """Heat produced, from the controller's heat output estimate."""

    _attr_native_value: float | None = None

    def __init__(self, entry: MhiConfigEntry, description: MhiSensorDescription) -> None:
        super().__init__(entry, description)
        self._integrator = _Integrator(entry.runtime_data.stale_after.total_seconds())
        self._attr_native_value = 0.0

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_sensor_data()) is not None and last.native_value is not None:
            self._attr_native_value = float(last.native_value)  # type: ignore[arg-type]
        self._integrate()

    @property
    def available(self) -> bool:
        return True

    @callback
    def _handle_coordinator_update(self) -> None:
        self._integrate()
        super()._handle_coordinator_update()

    def _integrate(self) -> None:
        added = self._integrator.add(dt_util.utcnow(), self.data.heat_output, self.data.stale)
        self._attr_native_value = round((self._attr_native_value or 0.0) + added, 4)


def _state_number(hass: HomeAssistant, entity_id: str) -> tuple[float, str | None] | None:
    state = hass.states.get(entity_id)
    if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
        return None
    try:
        return float(state.state), state.attributes.get("unit_of_measurement")
    except ValueError:
        return None


def power_watts(hass: HomeAssistant, entity_id: str) -> float | None:
    reading = _state_number(hass, entity_id)
    if reading is None:
        return None
    value, unit = reading
    return value * 1000 if unit == UnitOfPower.KILO_WATT else value


def energy_kwh(hass: HomeAssistant, entity_id: str) -> float | None:
    reading = _state_number(hass, entity_id)
    if reading is None:
        return None
    value, unit = reading
    return value / 1000 if unit == UnitOfEnergy.WATT_HOUR else value


class ElectricPowerSensor(MhiSensor):
    """Electric power as the unit reports it (estimate); names the user's meter so the card can show both."""

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attributes: dict[str, Any] = {
            "source": f"outdoor unit current (register 44866) x {ESTIMATE_VOLTAGE:.0f} V + electric addition (43084)"
        }
        if meter := self.entry.options.get(CONF_POWER_SENSOR):
            attributes["meter_entity"] = meter
        return attributes


class CopSensor(MhiSensor):
    """Instant COP estimate: heat output / electric power, only while the compressor runs."""

    @property
    def native_value(self) -> float | None:
        heat = self.data.heat_output
        power = power_watts(self.hass, self.entry.options[CONF_POWER_SENSOR])
        if not self.data.compressor_running or heat is None or power is None or power < COP_MIN_POWER_W:
            return None
        return round(heat * 1000 / power, 2)

    available = MhiEntity.available  # no estimate is "unknown", not unavailable


class DailyCopSensor(MhiEntity, RestoreSensor):
    """COP since local midnight: heat energy today / electric energy today (from the user's energy meter)."""

    def __init__(self, entry: MhiConfigEntry, description: MhiSensorDescription) -> None:
        super().__init__(entry, description)
        self._integrator = _Integrator(entry.runtime_data.stale_after.total_seconds())
        self._day: date | None = None
        self._heat_kwh = 0.0
        self._electric_start: float | None = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.attributes.get("day") == dt_util.now().date().isoformat():
            self._day = dt_util.now().date()
            self._heat_kwh = float(last.attributes.get("heat_kwh", 0.0))
            start = last.attributes.get("electric_start_kwh")
            self._electric_start = None if start is None else float(start)
        self._update()

    @property
    def available(self) -> bool:
        return True

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update()
        super()._handle_coordinator_update()

    def _update(self) -> None:
        today = dt_util.now().date()
        electric = energy_kwh(self.hass, self.entry.options[CONF_ENERGY_SENSOR])
        if self._day != today:
            self._day, self._heat_kwh, self._electric_start = today, 0.0, electric
        elif self._electric_start is None or (electric is not None and electric < self._electric_start):
            self._electric_start = electric  # first reading, or the meter was reset
        self._heat_kwh += self._integrator.add(dt_util.utcnow(), self.data.heat_output, self.data.stale)
        used = None if electric is None or self._electric_start is None else electric - self._electric_start
        self._attr_native_value = round(self._heat_kwh / used, 2) if used and used > 0.1 else None
        self._attr_extra_state_attributes = {
            "day": today.isoformat(),
            "heat_kwh": round(self._heat_kwh, 3),
            "electric_kwh": None if used is None else round(used, 3),
            "electric_start_kwh": self._electric_start,
        }
