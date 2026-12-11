"""Config flow: both transports, reconfigure, options."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_mqtt_message

from custom_components.mhi_heatpump import config_flow
from custom_components.mhi_heatpump.config_flow import unique_id_for
from custom_components.mhi_heatpump.const import (
    CONF_ADDRESS_MODE,
    CONF_DIAGNOSTICS,
    CONF_LIVE_INTERVAL,
    CONF_POWER_SENSOR,
    CONF_QOS,
    CONF_ROTATION_INTERVAL,
    CONF_SHORT_CYCLE,
    CONF_SLAVE,
    CONF_TOPIC,
    CONF_TRANSPORT,
    DOMAIN,
)

from ..fake_modbus40 import FakeModbus40
from .conftest import TOPIC, modbus_entry, mqtt_entry


@pytest.fixture(autouse=True)
def short_mqtt_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config_flow, "MQTT_TIMEOUT", 0.05)


async def start(hass: HomeAssistant, transport: str) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_NAME: "Heat pump", CONF_TRANSPORT: transport}
    )


async def finish_progress(hass: HomeAssistant, result: dict[str, Any]) -> dict[str, Any]:
    assert result["type"] is FlowResultType.SHOW_PROGRESS
    await hass.async_block_till_done()
    return await hass.config_entries.flow.async_configure(result["flow_id"])


async def subscribed(hass: HomeAssistant) -> None:
    """Let the progress task subscribe; block_till_done would wait for the whole MQTT timeout."""
    for _ in range(5):
        await asyncio.sleep(0)


def modbus_input(fake: FakeModbus40, **overrides: Any) -> dict[str, Any]:
    return {CONF_HOST: "127.0.0.1", CONF_PORT: fake.port, CONF_SLAVE: 1, CONF_ADDRESS_MODE: "id"} | overrides


# MQTT


async def test_mqtt_success(hass: HomeAssistant, mqtt_mock, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config_flow, "MQTT_TIMEOUT", 5)
    result = await start(hass, "mqtt")
    assert result["step_id"] == "mqtt"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_TOPIC: f"{TOPIC}/", CONF_QOS: "1"})
    await subscribed(hass)
    async_fire_mqtt_message(hass, f"{TOPIC}/live", '{"v": 1, "regs": {"40004": 45}}')
    result = await finish_progress(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Heat pump"
    assert result["data"] == {CONF_TRANSPORT: "mqtt", CONF_TOPIC: TOPIC, CONF_QOS: 1}
    assert result["result"].unique_id == unique_id_for("Heat pump", result["data"])
    assert TOPIC not in result["result"].unique_id


async def test_mqtt_no_data_then_retry(hass: HomeAssistant, mqtt_mock) -> None:
    result = await start(hass, "mqtt")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_TOPIC: TOPIC, CONF_QOS: "0"})
    result = await finish_progress(hass, result)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "mqtt"
    assert result["errors"] == {"base": "no_data"}


async def test_mqtt_bad_payload(hass: HomeAssistant, mqtt_mock, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config_flow, "MQTT_TIMEOUT", 0.3)
    result = await start(hass, "mqtt")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_TOPIC: TOPIC, CONF_QOS: "0"})
    await subscribed(hass)
    async_fire_mqtt_message(hass, f"{TOPIC}/live", '{"9c44": 45}')
    result = await finish_progress(hass, result)
    assert result["errors"] == {"base": "bad_payload"}


async def test_mqtt_not_configured(hass: HomeAssistant) -> None:
    result = await start(hass, "mqtt")
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "mqtt_not_configured"


async def test_mqtt_duplicate(hass: HomeAssistant, mqtt_mock) -> None:
    mqtt_entry().add_to_hass(hass)
    result = await start(hass, "mqtt")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_TOPIC: TOPIC, CONF_QOS: "0"})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_mqtt_reconfigure(hass: HomeAssistant, mqtt_mock, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config_flow, "MQTT_TIMEOUT", 5)
    entry = mqtt_entry()
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "mqtt"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_TOPIC: "other/hp", CONF_QOS: "0"})
    await subscribed(hass)
    async_fire_mqtt_message(hass, "other/hp/live", '{"v": 1, "regs": {"40004": 45}}')
    result = await finish_progress(hass, result)
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_TOPIC] == "other/hp"
    assert entry.unique_id == "mqtt_0000000000000000"


# Modbus TCP


async def test_modbus_success(hass: HomeAssistant, fake_modbus: FakeModbus40) -> None:
    result = await start(hass, "modbus_tcp")
    assert result["step_id"] == "modbus_tcp"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], modbus_input(fake_modbus))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_HOST] == "127.0.0.1"
    assert "127.0.0.1" not in result["result"].unique_id
    assert fake_modbus.rejected == []
    await hass.async_block_till_done(wait_background_tasks=True)
    await hass.config_entries.async_unload(result["result"].entry_id)


async def test_modbus_cannot_connect(hass: HomeAssistant, socket_enabled: None) -> None:
    result = await start(hass, "modbus_tcp")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: 1, CONF_SLAVE: 1, CONF_ADDRESS_MODE: "id"}
    )
    assert result["type"] is FlowResultType.FORM and result["errors"] == {"base": "cannot_connect"}


async def test_modbus_invalid_response(hass: HomeAssistant, fake_modbus: FakeModbus40) -> None:
    result = await start(hass, "modbus_tcp")
    # wrong address mode: 40004 - 40001 = 3 is not a register on the fake
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], modbus_input(fake_modbus, **{CONF_ADDRESS_MODE: "id-40001"})
    )
    assert result["errors"] == {"base": "invalid_response"}
    fake_modbus.regs[40004] = 0x8000
    result = await hass.config_entries.flow.async_configure(result["flow_id"], modbus_input(fake_modbus))
    assert result["errors"] == {"base": "invalid_response"}


async def test_modbus_duplicate(hass: HomeAssistant, fake_modbus: FakeModbus40) -> None:
    modbus_entry(fake_modbus).add_to_hass(hass)
    result = await start(hass, "modbus_tcp")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], modbus_input(fake_modbus))
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_modbus_reconfigure(hass: HomeAssistant, fake_modbus: FakeModbus40) -> None:
    entry = modbus_entry(fake_modbus)
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "modbus_tcp"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], modbus_input(fake_modbus, slave=2))
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_SLAVE] == 2
    await hass.async_block_till_done(wait_background_tasks=True)
    await hass.config_entries.async_unload(entry.entry_id)


# options


async def test_options(hass: HomeAssistant, fake_modbus: FakeModbus40) -> None:
    entry = modbus_entry(fake_modbus)
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert CONF_ROTATION_INTERVAL in result["data_schema"].schema
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_LIVE_INTERVAL: 90,
            CONF_ROTATION_INTERVAL: 1200,
            CONF_POWER_SENSOR: "sensor.hp_power",
            CONF_SHORT_CYCLE: 4,
            CONF_DIAGNOSTICS: True,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        CONF_LIVE_INTERVAL: 90,
        CONF_ROTATION_INTERVAL: 1200,
        CONF_POWER_SENSOR: "sensor.hp_power",
        CONF_SHORT_CYCLE: 4,
        CONF_DIAGNOSTICS: True,
    }
    await hass.async_block_till_done(wait_background_tasks=True)
    await hass.config_entries.async_unload(entry.entry_id)


async def test_options_mqtt_has_no_rotation(hass: HomeAssistant) -> None:
    entry: MockConfigEntry = mqtt_entry()
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert CONF_ROTATION_INTERVAL not in result["data_schema"].schema
