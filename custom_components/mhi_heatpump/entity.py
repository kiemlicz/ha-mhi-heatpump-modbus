"""Base entity and dynamic entity creation."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity, EntityDescription
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_DIAGNOSTICS, DOMAIN, MANUFACTURER, MODEL
from .coordinator import HeatPumpData, MhiConfigEntry, MhiCoordinator

type Exists = Callable[[HeatPumpData], bool]


def has(key: str) -> Exists:
    """The register answered with a valid value (sensors not fitted on the unit never do)."""
    return lambda data: data.get(key) is not None


def has_any(*keys: str) -> Exists:
    return lambda data: any(data.get(k) is not None for k in keys)


@dataclass(frozen=True, kw_only=True)
class MhiEntityDescription(EntityDescription):
    exists: Exists | None = None  # default: has(key)
    extra: bool = False  # only with the "diagnostic entities" option

    def present(self, data: HeatPumpData) -> bool:
        return (self.exists or has(self.key))(data)


def device_info(entry: MhiConfigEntry) -> DeviceInfo:
    data = entry.runtime_data.data
    version = data.get("software_version")
    return DeviceInfo(
        identifiers={(DOMAIN, str(entry.unique_id))},
        manufacturer=MANUFACTURER,
        model=MODEL,
        name=entry.title,
        sw_version=None if version is None else str(version),
    )


class MhiEntity(CoordinatorEntity[MhiCoordinator]):
    _attr_has_entity_name = True
    entity_description: MhiEntityDescription

    def __init__(self, entry: MhiConfigEntry, description: MhiEntityDescription) -> None:
        super().__init__(entry.runtime_data)
        self.entity_description = description
        self.entry = entry
        self._attr_unique_id = f"{entry.unique_id}_{description.key}"
        self._attr_translation_key = description.translation_key or description.key
        self._attr_device_info = device_info(entry)

    @property
    def data(self) -> HeatPumpData:
        return self.coordinator.data

    @property
    def available(self) -> bool:
        return super().available and not self.data.stale


def add_when_present[D: MhiEntityDescription](
    entry: MhiConfigEntry,
    descriptions: Iterable[D],
    factory: Callable[[MhiConfigEntry, D], Entity],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add each entity once its source has a valid value; data arrives over time (MQTT, rotation)."""
    coordinator = entry.runtime_data
    extra = bool(entry.options.get(CONF_DIAGNOSTICS, False))
    pending = [d for d in descriptions if extra or not d.extra]

    @callback
    def check() -> None:
        ready = [d for d in pending if d.present(coordinator.data)]
        if not ready:
            return
        for d in ready:
            pending.remove(d)
        async_add_entities([factory(entry, d) for d in ready])

    check()
    entry.async_on_unload(coordinator.async_add_listener(check))
