"""Heat energy, COP estimates, short cycling, diagnostics, card."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.mhi_heatpump import _file_digest, coordinator
from custom_components.mhi_heatpump.const import CARD_URL, CONF_ENERGY_SENSOR, CONF_POWER_SENSOR, DOMAIN
from custom_components.mhi_heatpump.diagnostics import async_get_config_entry_diagnostics

from .conftest import TOPIC, mqtt_entry, publish_scan
from .test_init import state


async def setup(hass: HomeAssistant, options: dict | None = None) -> MockConfigEntry:
    entry = mqtt_entry(options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_heat_energy_integrates_heat_output(hass: HomeAssistant, mqtt_mock, freezer) -> None:
    await setup(hass)
    publish_scan(hass)  # 5 kW, compressor running
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_heat_energy") == "0.0"
    freezer.tick(timedelta(seconds=60))
    publish_scan(hass, {44706: 7})
    await hass.async_block_till_done()
    assert float(state(hass, "sensor.heat_pump_heat_energy")) == pytest.approx(5 / 60, abs=1e-3)
    freezer.tick(timedelta(seconds=60))
    publish_scan(hass, {44457: 0})  # compressor stops: the last 7 kW still counts for the minute before
    await hass.async_block_till_done()
    total = 5 / 60 + 7 / 60
    assert float(state(hass, "sensor.heat_pump_heat_energy")) == pytest.approx(total, abs=1e-3)
    freezer.tick(timedelta(seconds=60))
    publish_scan(hass)
    await hass.async_block_till_done()
    assert float(state(hass, "sensor.heat_pump_heat_energy")) == pytest.approx(total, abs=1e-3)
    # a gap longer than 3 intervals is not integrated
    freezer.tick(timedelta(hours=1))
    publish_scan(hass)
    await hass.async_block_till_done()
    assert float(state(hass, "sensor.heat_pump_heat_energy")) == pytest.approx(total, abs=1e-3)


async def test_cop(hass: HomeAssistant, mqtt_mock) -> None:
    hass.states.async_set("sensor.hp_power", "1250", {"unit_of_measurement": "W"})
    await setup(hass, {CONF_POWER_SENSOR: "sensor.hp_power"})
    publish_scan(hass)
    await hass.async_block_till_done()
    cop = hass.states.get("sensor.heat_pump_cop_estimate")
    assert cop is not None and cop.state == "4.0"
    assert "1 kW resolution" in cop.attributes["source"]
    hass.states.async_set("sensor.hp_power", "2.5", {"unit_of_measurement": "kW"})
    publish_scan(hass)
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_cop_estimate") == "2.0"
    hass.states.async_set("sensor.hp_power", "200", {"unit_of_measurement": "W"})
    publish_scan(hass)
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_cop_estimate") == STATE_UNKNOWN
    hass.states.async_set("sensor.hp_power", "unavailable")
    publish_scan(hass)
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_cop_estimate") == STATE_UNKNOWN


async def test_electric_power_estimate(hass: HomeAssistant, mqtt_mock) -> None:
    await setup(hass)
    publish_scan(hass)  # 5.2 A, no electric addition
    await hass.async_block_till_done()
    power = hass.states.get("sensor.heat_pump_electric_power_estimate")
    assert power is not None and power.state == "1196"
    assert "meter_entity" not in power.attributes
    publish_scan(hass, {44866: 30, 43084: 300})  # 3.0 A + 3 kW heater
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_electric_power_estimate") == "3690"


async def test_electric_power_names_meter(hass: HomeAssistant, mqtt_mock) -> None:
    hass.states.async_set("sensor.hp_power", "1250", {"unit_of_measurement": "W"})
    await setup(hass, {CONF_POWER_SENSOR: "sensor.hp_power"})
    publish_scan(hass)
    await hass.async_block_till_done()
    power = hass.states.get("sensor.heat_pump_electric_power_estimate")
    assert power is not None and power.attributes["meter_entity"] == "sensor.hp_power"


async def test_cop_today(hass: HomeAssistant, mqtt_mock, freezer) -> None:
    hass.states.async_set("sensor.hp_energy", "1000.0", {"unit_of_measurement": "kWh"})
    await setup(hass, {CONF_ENERGY_SENSOR: "sensor.hp_energy"})
    publish_scan(hass)
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_cop_today_estimate") == STATE_UNKNOWN
    for _ in range(60):  # one hour at 5 kW: 5 kWh of heat
        freezer.tick(timedelta(seconds=60))
        publish_scan(hass)
        await hass.async_block_till_done()
    hass.states.async_set("sensor.hp_energy", "1001.25", {"unit_of_measurement": "kWh"})
    publish_scan(hass)
    await hass.async_block_till_done()
    cop = hass.states.get("sensor.heat_pump_cop_today_estimate")
    assert cop is not None and float(cop.state) == pytest.approx(4.0, abs=0.01)
    assert cop.attributes["electric_kwh"] == 1.25


async def test_no_cop_without_sensors(hass: HomeAssistant, mqtt_mock) -> None:
    await setup(hass)
    publish_scan(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.heat_pump_cop_estimate") is None
    assert hass.states.get("sensor.heat_pump_cop_today_estimate") is None


async def test_short_cycling(hass: HomeAssistant, mqtt_mock, monkeypatch: pytest.MonkeyPatch) -> None:
    clock = [1000.0]
    monkeypatch.setattr(coordinator.time, "monotonic", lambda: clock[0])
    await setup(hass)
    publish_scan(hass)
    await hass.async_block_till_done()
    assert state(hass, "binary_sensor.heat_pump_compressor_short_cycling") == STATE_UNKNOWN
    assert state(hass, "sensor.heat_pump_compressor_starts_per_hour") == STATE_UNKNOWN
    for starts in (21991, 21992, 21993, 21994):
        clock[0] += 900
        publish_scan(hass, {44069: starts})
        await hass.async_block_till_done()
    sensor = hass.states.get("binary_sensor.heat_pump_compressor_short_cycling")
    assert sensor is not None and sensor.state == STATE_ON
    assert sensor.attributes["starts_last_hour"] == 4 and sensor.attributes["threshold"] == 3
    clock[0] += 3600
    publish_scan(hass, {44069: 21995})
    await hass.async_block_till_done()
    assert state(hass, "binary_sensor.heat_pump_compressor_short_cycling") == STATE_OFF
    assert state(hass, "sensor.heat_pump_compressor_starts_per_hour") == "1.0"
    publish_scan(hass, {44069: 5})  # counter reset
    await hass.async_block_till_done()
    assert state(hass, "binary_sensor.heat_pump_compressor_short_cycling") == STATE_UNKNOWN


async def test_diagnostics_redacted(hass: HomeAssistant, mqtt_mock) -> None:
    hass.states.async_set("sensor.hp_power", "1250", {"unit_of_measurement": "W"})
    entry = await setup(hass, {CONF_POWER_SENSOR: "sensor.hp_power"})
    publish_scan(hass)
    await hass.async_block_till_done()
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    text = str(diagnostics)
    assert TOPIC not in text and "sensor.hp_power" not in text
    assert diagnostics["coordinator"]["registers"]["40004"] == 45
    assert diagnostics["coordinator"]["values"]["outdoor_temperature"] == 4.5


async def test_card_served(hass: HomeAssistant, hass_client) -> None:
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_client()
    resp = await client.get(CARD_URL)
    assert resp.status == 200
    assert "mhi-heatpump-card" in await resp.text()


def test_card_url_changes_with_content(tmp_path: Path) -> None:
    bundle = tmp_path / "card.js"
    bundle.write_text("a")
    first = _file_digest(bundle)
    bundle.write_text("b")
    assert _file_digest(bundle) != first
