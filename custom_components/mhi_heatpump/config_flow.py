"""Config flow: transport choice, transport settings (validated), reconfigure and options."""

from __future__ import annotations

import asyncio
import hashlib
import logging
from collections.abc import Mapping
from typing import Any

import probatio as vol
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import AbortFlow
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api.decoder import Decoder
from .api.modbus_tcp import ADDRESS_ID, ADDRESS_MODES, DEFAULT_PORT, DEFAULT_SLAVE, ModbusTcpReader
from .api.mqtt import PayloadError, parse_payload
from .api.registers import BY_KEY, WORD_SWAP
from .api.transport import TransportError
from .const import (
    CONF_ADDRESS_MODE,
    CONF_DIAGNOSTICS,
    CONF_ENERGY_SENSOR,
    CONF_LIVE_INTERVAL,
    CONF_POWER_SENSOR,
    CONF_QOS,
    CONF_ROTATION_INTERVAL,
    CONF_SHORT_CYCLE,
    CONF_SLAVE,
    CONF_TOPIC,
    CONF_TRANSPORT,
    DEFAULT_LIVE_INTERVAL,
    DEFAULT_ROTATION_INTERVAL,
    DEFAULT_SHORT_CYCLE,
    DOMAIN,
    EXAMPLE_TOPIC,
    MIN_LIVE_INTERVAL,
    MIN_ROTATION_INTERVAL,
    MQTT_VALIDATE_CYCLES,
    TRANSPORT_MODBUS_TCP,
    TRANSPORT_MQTT,
    TRANSPORTS,
)

_LOGGER = logging.getLogger(__name__)

MQTT_TIMEOUT = MQTT_VALIDATE_CYCLES * DEFAULT_LIVE_INTERVAL  # seconds; patched in tests
DEFAULT_NAME = "Heat pump"


def unique_id_for(name: str, data: Mapping[str, Any]) -> str:
    """Name plus a hash of the endpoint: no address or topic in clear text."""
    if data[CONF_TRANSPORT] == TRANSPORT_MQTT:
        endpoint = f"mqtt:{data[CONF_TOPIC]}"
    else:
        endpoint = f"tcp:{data[CONF_HOST]}:{data[CONF_PORT]}:{data[CONF_SLAVE]}"
    digest = hashlib.sha256(f"{name}|{endpoint}".encode()).hexdigest()[:16]
    return f"{data[CONF_TRANSPORT]}_{digest}"


def _select(options: list[str] | tuple[str, ...], key: str) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(options=list(options), translation_key=key, mode=SelectSelectorMode.LIST)
    )


def _number(minimum: int, maximum: int, unit: str | None = None) -> NumberSelector:
    config = NumberSelectorConfig(min=minimum, max=maximum, step=1, mode=NumberSelectorMode.BOX)
    if unit:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


def mqtt_schema(defaults: Mapping[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_TOPIC, description={"suggested_value": defaults.get(CONF_TOPIC, EXAMPLE_TOPIC)}): str,
            vol.Required(CONF_QOS, default=str(defaults.get(CONF_QOS, 0))): _select(["0", "1"], CONF_QOS),
        }
    )


def modbus_schema(defaults: Mapping[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, vol.UNDEFINED)): str,
            vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)): _number(1, 65535),
            vol.Required(CONF_SLAVE, default=defaults.get(CONF_SLAVE, DEFAULT_SLAVE)): _number(1, 247),
            vol.Required(CONF_ADDRESS_MODE, default=defaults.get(CONF_ADDRESS_MODE, ADDRESS_ID)): _select(
                ADDRESS_MODES, CONF_ADDRESS_MODE
            ),
        }
    )


async def validate_modbus(data: Mapping[str, Any]) -> str | None:
    """Read 40004 (outdoor temperature) and 48852 (word swap); error key or None."""
    reader = ModbusTcpReader(data[CONF_HOST], int(data[CONF_PORT]), int(data[CONF_SLAVE]), data[CONF_ADDRESS_MODE])
    try:
        outdoor = await reader.read_register(BY_KEY["outdoor_temperature"])
        swap = await reader.read(WORD_SWAP)
    except TransportError as err:
        _LOGGER.debug("Cannot connect: %s", err)
        return "cannot_connect"
    finally:
        await reader.close()
    if outdoor is None or swap is None or Decoder({40004: outdoor[0]}).value("outdoor_temperature") is None:
        return "invalid_response"
    return None


async def wait_for_mqtt(hass: HomeAssistant, topic: str, qos: int) -> str | None:
    """Wait for a valid message on <topic>/+; error key or None."""
    from homeassistant.components import mqtt  # noqa: PLC0415 - mqtt is an after_dependency

    loop = asyncio.get_running_loop()
    received: asyncio.Future[None] = loop.create_future()
    bad = 0

    @callback
    def message(msg: mqtt.ReceiveMessage) -> None:
        nonlocal bad
        try:
            parsed = parse_payload(msg.payload)
        except PayloadError:
            bad += 1
            return
        if parsed.regs and not received.done():
            received.set_result(None)

    unsubscribe = await mqtt.async_subscribe(hass, f"{topic.rstrip('/')}/+", message, qos, encoding=None)
    try:
        async with asyncio.timeout(MQTT_TIMEOUT):
            await received
    except TimeoutError:
        return "bad_payload" if bad else "no_data"
    finally:
        unsubscribe()
    return None


class MhiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a heat pump."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._name = DEFAULT_NAME
        self._mqtt_task: asyncio.Task[str | None] | None = None
        self._errors: dict[str, str] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> MhiOptionsFlow:
        return MhiOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._name = user_input[CONF_NAME]
            self._data = {CONF_TRANSPORT: user_input[CONF_TRANSPORT]}
            if user_input[CONF_TRANSPORT] == TRANSPORT_MQTT:
                return await self.async_step_mqtt()
            return await self.async_step_modbus_tcp()
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_TRANSPORT, default=TRANSPORT_MQTT): _select(TRANSPORTS, CONF_TRANSPORT),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_mqtt(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if "mqtt" not in self.hass.config.components:
            return self.async_abort(reason="mqtt_not_configured")
        if user_input is not None:
            data = {
                CONF_TRANSPORT: TRANSPORT_MQTT,
                CONF_TOPIC: user_input[CONF_TOPIC].strip().rstrip("/"),
                CONF_QOS: int(user_input[CONF_QOS]),
            }
            self._abort_if_endpoint_used({CONF_TOPIC: data[CONF_TOPIC]})
            self._data = data
            self._errors = {}
            return await self.async_step_mqtt_wait()
        errors, self._errors = self._errors, {}
        defaults = self._data if self._data.get(CONF_TOPIC) else self._current_data()
        return self.async_show_form(step_id="mqtt", data_schema=mqtt_schema(defaults), errors=errors)

    async def async_step_mqtt_wait(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._mqtt_task is None:
            self._mqtt_task = self.hass.async_create_task(
                wait_for_mqtt(self.hass, self._data[CONF_TOPIC], self._data[CONF_QOS])
            )
        if not self._mqtt_task.done():
            return self.async_show_progress(
                step_id="mqtt_wait",
                progress_action="wait_mqtt",
                description_placeholders={"topic": f"{self._data[CONF_TOPIC]}/+", "seconds": str(MQTT_TIMEOUT)},
                progress_task=self._mqtt_task,
            )
        error = self._mqtt_task.result()
        self._mqtt_task = None
        if error:
            self._errors = {"base": error}
            return self.async_show_progress_done(next_step_id="mqtt")
        return self.async_show_progress_done(next_step_id="finish")

    async def async_step_modbus_tcp(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {
                CONF_TRANSPORT: TRANSPORT_MODBUS_TCP,
                CONF_HOST: user_input[CONF_HOST].strip(),
                CONF_PORT: int(user_input[CONF_PORT]),
                CONF_SLAVE: int(user_input[CONF_SLAVE]),
                CONF_ADDRESS_MODE: user_input[CONF_ADDRESS_MODE],
            }
            self._abort_if_endpoint_used({k: data[k] for k in (CONF_HOST, CONF_PORT, CONF_SLAVE)})
            if (error := await validate_modbus(data)) is None:
                self._data = data
                return await self.async_step_finish()
            errors["base"] = error
        defaults = user_input or self._current_data()
        return self.async_show_form(step_id="modbus_tcp", data_schema=modbus_schema(defaults), errors=errors)

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self.source == SOURCE_RECONFIGURE:
            entry = self._get_reconfigure_entry()
            return self.async_update_reload_and_abort(entry, data=self._data)
        await self.async_set_unique_id(unique_id_for(self._name, self._data))
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=self._name, data=self._data)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        self._data = {}
        if entry.data[CONF_TRANSPORT] == TRANSPORT_MQTT:
            return await self.async_step_mqtt()
        return await self.async_step_modbus_tcp()

    def _current_data(self) -> Mapping[str, Any]:
        return self._get_reconfigure_entry().data if self.source == SOURCE_RECONFIGURE else {}

    @callback
    def _abort_if_endpoint_used(self, match: Mapping[str, Any]) -> None:
        """Duplicates are other entries with the same endpoint (not the one being reconfigured)."""
        current = self._get_reconfigure_entry().entry_id if self.source == SOURCE_RECONFIGURE else None
        for entry in self._async_current_entries(include_ignore=False):
            if entry.entry_id != current and all(entry.data.get(k) == v for k, v in match.items()):
                raise AbortFlow("already_configured")


class MhiOptionsFlow(OptionsFlow):
    """Intervals, COP sensors, short-cycle threshold, diagnostic entities."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data={k: v for k, v in user_input.items() if v not in (None, "")})
        options = self.config_entry.options
        polling = self.config_entry.data[CONF_TRANSPORT] == TRANSPORT_MODBUS_TCP
        fields: dict[Any, Any] = {
            vol.Required(CONF_LIVE_INTERVAL, default=options.get(CONF_LIVE_INTERVAL, DEFAULT_LIVE_INTERVAL)): _number(
                MIN_LIVE_INTERVAL, 3600, "s"
            ),
        }
        if polling:
            fields[
                vol.Required(
                    CONF_ROTATION_INTERVAL, default=options.get(CONF_ROTATION_INTERVAL, DEFAULT_ROTATION_INTERVAL)
                )
            ] = _number(MIN_ROTATION_INTERVAL, 86400, "s")
        fields |= {
            vol.Optional(
                CONF_POWER_SENSOR, description={"suggested_value": options.get(CONF_POWER_SENSOR)}
            ): EntitySelector(EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.POWER)),
            vol.Optional(
                CONF_ENERGY_SENSOR, description={"suggested_value": options.get(CONF_ENERGY_SENSOR)}
            ): EntitySelector(EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.ENERGY)),
            vol.Required(CONF_SHORT_CYCLE, default=options.get(CONF_SHORT_CYCLE, DEFAULT_SHORT_CYCLE)): _number(1, 30),
            vol.Required(CONF_DIAGNOSTICS, default=options.get(CONF_DIAGNOSTICS, False)): BooleanSelector(),
        }
        return self.async_show_form(step_id="init", data_schema=vol.Schema(fields))
