"""Binary sensors: on/off registers and problem sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HeatPumpData, MhiConfigEntry
from .entity import MhiEntity, MhiEntityDescription, add_when_present, has, has_any

PARALLEL_UPDATES = 0

DIAGNOSTIC = EntityCategory.DIAGNOSTIC
RUNNING = BinarySensorDeviceClass.RUNNING
PROBLEM = BinarySensorDeviceClass.PROBLEM


@dataclass(frozen=True, kw_only=True)
class MhiBinarySensorDescription(MhiEntityDescription, BinarySensorEntityDescription):
    is_on: Callable[[HeatPumpData], bool | None] | None = None  # default: register != 0
    attributes: Callable[[HeatPumpData, MhiConfigEntry], dict[str, Any]] | None = None
    always_available: bool = False


def flag(key: str, **kwargs: Any) -> MhiBinarySensorDescription:
    return MhiBinarySensorDescription(key=key, **kwargs)


def _short_cycling(data: HeatPumpData, threshold: int) -> bool | None:
    starts = data.starts_per_hour
    return None if starts is None else starts > threshold


BINARY_SENSORS: tuple[MhiBinarySensorDescription, ...] = (
    flag("compressor_running", device_class=RUNNING, is_on=lambda data: data.compressor_running),
    flag("supply_pump", device_class=RUNNING),
    flag("freeze_protection"),
    flag("extra_addition", device_class=RUNNING),
    flag("silent_mode"),
    flag("allow_addition", entity_category=DIAGNOSTIC),
    flag("allow_heating", entity_category=DIAGNOSTIC),
    flag("hot_water_production", entity_category=DIAGNOSTIC),
    flag("holiday"),
    flag("hz_down_mode", entity_category=DIAGNOSTIC),
    flag("hw_comfort_addition", device_class=RUNNING, entity_category=DIAGNOSTIC, extra=True),
    flag("sg_ready_input_a", entity_category=DIAGNOSTIC, extra=True),
    flag("sg_ready_input_b", entity_category=DIAGNOSTIC, extra=True),
    MhiBinarySensorDescription(
        key="defrosting",
        device_class=RUNNING,
        is_on=lambda data: None if data.option("defrost") is None else data.option("defrost") != "no",
        exists=lambda data: data.option("defrost") is not None,
    ),
    # problems
    MhiBinarySensorDescription(
        key="alarm_active",
        device_class=PROBLEM,
        is_on=lambda data: data.alarm,
        exists=has_any("alarm", "outdoor_unit_alarm"),
        attributes=lambda data, _entry: {
            "alarm": data.get("alarm"),
            "outdoor_unit_alarm": data.get("outdoor_unit_alarm"),
        },
    ),
    MhiBinarySensorDescription(
        key="outdoor_unit_protection",
        device_class=PROBLEM,
        exists=has("protection_status"),
        is_on=lambda data: None if data.get("protection_status") is None else data.get("protection_status") != 0,
        attributes=lambda data, _entry: {"code": data.get("protection_status")},
    ),
    MhiBinarySensorDescription(
        key="data_stale",
        device_class=PROBLEM,
        entity_category=DIAGNOSTIC,
        exists=lambda _data: True,
        always_available=True,
        attributes=lambda data, _entry: {
            "last_update": data.last_update.isoformat() if data.last_update else None,
        },
    ),
    MhiBinarySensorDescription(
        key="short_cycling",
        device_class=PROBLEM,
        exists=has("compressor_starts"),
        attributes=lambda data, entry: {
            "starts_last_hour": data.starts_per_hour,
            "threshold": entry.runtime_data.short_cycle_starts,
        },
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: MhiConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    add_when_present(entry, BINARY_SENSORS, MhiBinarySensor, async_add_entities)


class MhiBinarySensor(MhiEntity, BinarySensorEntity):
    entity_description: MhiBinarySensorDescription

    @property
    def is_on(self) -> bool | None:
        d = self.entity_description
        if d.key == "short_cycling":
            return _short_cycling(self.data, self.coordinator.short_cycle_starts)
        if d.key == "data_stale":
            # a failed Modbus TCP cycle leaves the last data in place
            return self.data.stale or not self.coordinator.last_update_success
        if d.is_on is not None:
            return d.is_on(self.data)
        return self.data.on(d.key)

    @property
    def available(self) -> bool:
        if self.entity_description.always_available:
            return True
        return super().available and (self.entity_description.key == "short_cycling" or self.is_on is not None)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        d = self.entity_description
        return d.attributes(self.data, self.entry) if d.attributes else None
