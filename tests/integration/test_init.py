"""Setup, entities per capability, derived values, availability."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.mhi_heatpump.const import CONF_DIAGNOSTICS, DOMAIN

from ..fake_modbus40 import FakeModbus40
from .conftest import modbus_entry, mqtt_entry, publish_scan


def state(hass: HomeAssistant, entity_id: str) -> str:
    current = hass.states.get(entity_id)
    assert current is not None, f"{entity_id} missing"
    return current.state


async def test_no_entities_before_data(hass: HomeAssistant, mqtt_setup: MockConfigEntry) -> None:
    assert mqtt_setup.state is ConfigEntryState.LOADED
    entities = er.async_entries_for_config_entry(er.async_get(hass), mqtt_setup.entry_id)
    assert [e.entity_id for e in entities] == ["binary_sensor.heat_pump_data_stale"]
    assert state(hass, "binary_sensor.heat_pump_data_stale") == STATE_ON


async def test_entities_from_scan(hass: HomeAssistant, mqtt_loaded: MockConfigEntry) -> None:
    assert state(hass, "sensor.heat_pump_outdoor_temperature") == "4.5"
    assert state(hass, "sensor.heat_pump_degree_minutes") == "-68.9"
    assert state(hass, "sensor.heat_pump_compressor_starts") == "21990"
    assert state(hass, "sensor.heat_pump_compressor_operating_time") == "13336"
    assert state(hass, "sensor.heat_pump_outdoor_unit_current") == "5.2"
    assert state(hass, "sensor.heat_pump_fan_speed_step") == "4"
    assert state(hass, "sensor.heat_pump_priority") == "heating"
    assert state(hass, "sensor.heat_pump_hot_water_mode") == "normal"
    assert state(hass, "binary_sensor.heat_pump_compressor") == STATE_ON
    assert state(hass, "binary_sensor.heat_pump_data_stale") == STATE_OFF
    # derived
    assert state(hass, "sensor.heat_pump_operating_state") == "heating"
    assert state(hass, "sensor.heat_pump_heat_output") == "5.0"
    assert state(hass, "sensor.heat_pump_temperature_lift") == "34.7"
    assert state(hass, "sensor.heat_pump_condenser_dt") == "4.6"
    assert state(hass, "binary_sensor.heat_pump_alarm") == STATE_OFF
    assert state(hass, "binary_sensor.heat_pump_outdoor_unit_protection") == STATE_OFF
    assert state(hass, "binary_sensor.heat_pump_defrosting") == STATE_OFF
    # not fitted on this unit: no entity at all
    for missing in ("flow", "return_temperature", "room_temperature", "outdoor_temperature_average_24h"):
        assert hass.states.get(f"sensor.heat_pump_{missing}") is None, missing
    # extra diagnostics only with the option
    assert hass.states.get("sensor.heat_pump_base_card_relays") is None
    # accessories read as 0: created, disabled
    registry = er.async_get(hass)
    current = registry.async_get("sensor.heat_pump_current_l1")
    assert current is not None and current.disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_device_info(hass: HomeAssistant, mqtt_loaded: MockConfigEntry) -> None:
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, str(mqtt_loaded.unique_id)), mqtt_loaded.entry_id
    )
    assert device is not None
    assert device.manufacturer == "Mitsubishi Heavy Industries"
    assert device.model == "RC-HY40 (MODBUS40M)"


async def test_sensor_appears_when_fitted(hass: HomeAssistant, mqtt_loaded: MockConfigEntry) -> None:
    assert hass.states.get("sensor.heat_pump_flow") is None
    publish_scan(hass, {40072: 125}, "slow")
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_flow") == "12.5"


async def test_failed_read_makes_entity_unavailable(hass: HomeAssistant, mqtt_loaded: MockConfigEntry) -> None:
    publish_scan(hass, {40013: None})
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_hot_water_top") == STATE_UNAVAILABLE
    assert state(hass, "sensor.heat_pump_outdoor_temperature") == "4.5"


async def test_bad_payload_ignored(hass: HomeAssistant, mqtt_loaded: MockConfigEntry, caplog) -> None:
    from pytest_homeassistant_custom_component.common import async_fire_mqtt_message

    async_fire_mqtt_message(hass, "heatpump/modbus/live", '{"9c44": 45}')
    async_fire_mqtt_message(hass, "heatpump/modbus/live", "garbage")
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_outdoor_temperature") == "4.5"
    assert caplog.text.count("Ignoring message on heatpump/modbus/live") == 1
    assert mqtt_loaded.runtime_data.transport.bad_payloads == 2


async def test_stale_and_back(hass: HomeAssistant, mqtt_loaded: MockConfigEntry, freezer, caplog) -> None:
    freezer.tick(timedelta(seconds=181))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert state(hass, "binary_sensor.heat_pump_data_stale") == STATE_ON
    assert state(hass, "sensor.heat_pump_outdoor_temperature") == STATE_UNAVAILABLE
    assert caplog.text.count("No data from the heat pump") == 1
    freezer.tick(timedelta(seconds=120))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert caplog.text.count("No data from the heat pump") == 1  # one warning per outage
    publish_scan(hass)
    await hass.async_block_till_done()
    assert state(hass, "binary_sensor.heat_pump_data_stale") == STATE_OFF
    assert state(hass, "sensor.heat_pump_outdoor_temperature") == "4.5"


async def test_operating_states(hass: HomeAssistant, mqtt_loaded: MockConfigEntry) -> None:
    cases = [
        ({44703: 1}, "defrost"),
        ({44703: 0, 43086: 20}, "hot_water"),
        ({43086: 10}, "off"),
        ({43086: 30, 44457: 0, 43084: 0}, "standby"),
        ({43084: 300}, "heating"),
    ]
    for regs, expected in cases:
        publish_scan(hass, regs)
        await hass.async_block_till_done()
        assert state(hass, "sensor.heat_pump_operating_state") == expected, regs
    assert state(hass, "sensor.heat_pump_heat_output") == "0.0"  # compressor off


async def test_alarm_and_protection(hass: HomeAssistant, mqtt_loaded: MockConfigEntry) -> None:
    publish_scan(hass, {44075: 162, 44702: 3})
    await hass.async_block_till_done()
    alarm = hass.states.get("binary_sensor.heat_pump_alarm")
    assert alarm is not None and alarm.state == STATE_ON and alarm.attributes["outdoor_unit_alarm"] == 162
    assert state(hass, "binary_sensor.heat_pump_outdoor_unit_protection") == STATE_ON


async def test_word_swap_respected(hass: HomeAssistant, mqtt_loaded: MockConfigEntry) -> None:
    publish_scan(hass, {48852: 0, 44069: 0, 44070: 21991}, "slow")
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_compressor_starts") == "21991"


async def test_diagnostic_entities_option(hass: HomeAssistant, mqtt_mock) -> None:
    entry = mqtt_entry({CONF_DIAGNOSTICS: True})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    publish_scan(hass)
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_base_card_relays") == "6"


async def test_unload(hass: HomeAssistant, mqtt_loaded: MockConfigEntry) -> None:
    assert await hass.config_entries.async_unload(mqtt_loaded.entry_id)
    await hass.async_block_till_done()
    assert mqtt_loaded.state is ConfigEntryState.NOT_LOADED
    publish_scan(hass, {40004: 99})
    await hass.async_block_till_done()


async def test_modbus_tcp_entry(hass: HomeAssistant, fake_modbus: FakeModbus40) -> None:
    entry = modbus_entry(fake_modbus)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert state(hass, "sensor.heat_pump_outdoor_temperature") == "4.5"
    assert state(hass, "sensor.heat_pump_operating_state") == "heating"
    assert fake_modbus.rejected == []
    first = len(fake_modbus.requests)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(fake_modbus.requests) > first
    assert {function for function, _a, _c in fake_modbus.requests} == {3}
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_modbus_tcp_unreachable_goes_unavailable_when_stale(
    hass: HomeAssistant, fake_modbus: FakeModbus40
) -> None:
    """A failed cycle keeps recent data; unavailable only once data is 3 intervals old."""
    entry = modbus_entry(fake_modbus)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await fake_modbus.stop()
    transport = entry.runtime_data.transport
    transport._reader._client.close()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_outdoor_temperature") == "4.5"
    # pymodbus does not run under a frozen clock, so age the data instead
    transport.cache.last_update -= timedelta(seconds=181)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "sensor.heat_pump_outdoor_temperature") == STATE_UNAVAILABLE
    assert state(hass, "binary_sensor.heat_pump_data_stale") == STATE_ON
    assert await hass.config_entries.async_unload(entry.entry_id)
