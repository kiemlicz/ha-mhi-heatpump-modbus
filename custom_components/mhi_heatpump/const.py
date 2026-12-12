"""Constants for the MHI Heat Pump integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "mhi_heatpump"
MANUFACTURER: Final = "Mitsubishi Heavy Industries"
MODEL: Final = "RC-HY40 (MODBUS40M)"

CONF_TRANSPORT: Final = "transport"
TRANSPORT_MQTT: Final = "mqtt"
TRANSPORT_MODBUS_TCP: Final = "modbus_tcp"
TRANSPORTS: Final = (TRANSPORT_MQTT, TRANSPORT_MODBUS_TCP)

CONF_TOPIC: Final = "topic"
CONF_QOS: Final = "qos"
CONF_SLAVE: Final = "slave"
CONF_ADDRESS_MODE: Final = "address_mode"

CONF_LIVE_INTERVAL: Final = "live_interval"
CONF_ROTATION_INTERVAL: Final = "rotation_interval"
CONF_POWER_SENSOR: Final = "power_sensor"
CONF_ENERGY_SENSOR: Final = "energy_sensor"
CONF_SHORT_CYCLE: Final = "short_cycle_starts"
CONF_DIAGNOSTICS: Final = "diagnostic_entities"

EXAMPLE_TOPIC: Final = "heatpump/modbus"
DEFAULT_LIVE_INTERVAL: Final = 60
MIN_LIVE_INTERVAL: Final = 30
DEFAULT_ROTATION_INTERVAL: Final = 900
MIN_ROTATION_INTERVAL: Final = 300
DEFAULT_SHORT_CYCLE: Final = 3
STALE_AFTER_CYCLES: Final = 3
MQTT_VALIDATE_CYCLES: Final = 2

COP_MIN_POWER_W: Final = 300.0
# assumed single-phase supply of the outdoor unit, for the electric power estimate
ESTIMATE_VOLTAGE: Final = 230.0

CARD_URL: Final = "/mhi_heatpump/mhi-heatpump-card.js"
