"""MHI Heat Pump (RC-HY40 Modbus) integration. Read-only."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .api.modbus_tcp import ADDRESS_ID, DEFAULT_PORT, DEFAULT_SLAVE, ModbusTcpReader, ModbusTcpTransport
from .api.schedule import Schedule
from .api.transport import RegisterCache, TransportError
from .const import (
    CARD_URL,
    CONF_ADDRESS_MODE,
    CONF_LIVE_INTERVAL,
    CONF_QOS,
    CONF_ROTATION_INTERVAL,
    CONF_SLAVE,
    CONF_TOPIC,
    CONF_TRANSPORT,
    DEFAULT_LIVE_INTERVAL,
    DEFAULT_ROTATION_INTERVAL,
    DOMAIN,
    MIN_LIVE_INTERVAL,
    TRANSPORT_MODBUS_TCP,
)
from .coordinator import MhiConfigEntry, MhiCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD_FILE = Path(__file__).parent / "www" / "mhi-heatpump-card.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    await _register_card(hass)
    return True


async def _register_card(hass: HomeAssistant) -> None:
    """Serve the bundled card and load it on every dashboard (storage and YAML mode)."""
    if hass.http is None or not await hass.async_add_executor_job(CARD_FILE.is_file):
        return
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=True)])
    if "frontend" in hass.config.components:
        # frontend is an after_dependency: import only when it is loaded
        from homeassistant.components.frontend import add_extra_js_url  # noqa: PLC0415

        # content hash: browsers refetch whenever the bundle changes, even within one version
        digest = await hass.async_add_executor_job(_file_digest, CARD_FILE)
        add_extra_js_url(hass, f"{CARD_URL}?v={digest}")


def _file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def build_transport(hass: HomeAssistant, entry: MhiConfigEntry) -> RegisterCache:
    data, options = entry.data, entry.options
    if data[CONF_TRANSPORT] == TRANSPORT_MODBUS_TCP:
        reader = ModbusTcpReader(
            data[CONF_HOST],
            int(data.get(CONF_PORT, DEFAULT_PORT)),
            int(data.get(CONF_SLAVE, DEFAULT_SLAVE)),
            data.get(CONF_ADDRESS_MODE, ADDRESS_ID),
        )
        live = max(int(options.get(CONF_LIVE_INTERVAL, DEFAULT_LIVE_INTERVAL)), MIN_LIVE_INTERVAL)
        rotation = int(options.get(CONF_ROTATION_INTERVAL, DEFAULT_ROTATION_INTERVAL))
        return ModbusTcpTransport(reader, Schedule(live, rotation))
    from .mqtt_transport import MqttTransport  # noqa: PLC0415 - mqtt is an after_dependency

    return MqttTransport(hass, data[CONF_TOPIC], int(data.get(CONF_QOS, 0)))


async def async_setup_entry(hass: HomeAssistant, entry: MhiConfigEntry) -> bool:
    coordinator = MhiCoordinator(hass, entry, build_transport(hass, entry))
    try:
        await coordinator.async_start()
    except TransportError as err:
        await coordinator.async_stop()
        raise ConfigEntryNotReady(str(err)) from err
    entry.runtime_data = coordinator
    entry.async_on_unload(coordinator.async_stop)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if coordinator.polling:
        # a cycle takes ~45 s on an RS-485 bridge: do not hold up startup, entities appear as values arrive
        entry.async_create_background_task(hass, coordinator.async_refresh(), f"{DOMAIN} first read")
    entry.async_on_unload(entry.add_update_listener(_options_updated))
    return True


async def _options_updated(hass: HomeAssistant, entry: MhiConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: MhiConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
