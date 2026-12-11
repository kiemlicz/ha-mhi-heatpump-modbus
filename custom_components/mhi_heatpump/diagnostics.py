"""Diagnostics with the endpoint redacted."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .const import CONF_ENERGY_SENSOR, CONF_POWER_SENSOR, CONF_TOPIC
from .coordinator import MhiConfigEntry

TO_REDACT = {CONF_HOST, CONF_TOPIC, CONF_POWER_SENSOR, CONF_ENERGY_SENSOR, "unique_id", "title"}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: MhiConfigEntry) -> dict[str, Any]:
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "coordinator": entry.runtime_data.diagnostics(),
    }
