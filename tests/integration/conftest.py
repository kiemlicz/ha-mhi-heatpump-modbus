"""Home Assistant fixtures."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_mqtt_message

from custom_components.mhi_heatpump.api.mqtt import build_payload
from custom_components.mhi_heatpump.const import (
    CONF_ADDRESS_MODE,
    CONF_QOS,
    CONF_SLAVE,
    CONF_TOPIC,
    CONF_TRANSPORT,
    DOMAIN,
    TRANSPORT_MODBUS_TCP,
    TRANSPORT_MQTT,
)

from ..conftest import load_scan
from ..fake_modbus40 import FakeModbus40

TOPIC = "heatpump/modbus"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    return


@pytest.fixture
def expected_lingering_timers() -> bool:
    """The mocked MQTT client leaves its periodic housekeeping timer behind."""
    return True


def mqtt_entry(options: dict | None = None) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Heat pump",
        unique_id="mqtt_0000000000000000",
        data={CONF_TRANSPORT: TRANSPORT_MQTT, CONF_TOPIC: TOPIC, CONF_QOS: 0},
        options=options or {},
    )


def publish_scan(hass: HomeAssistant, regs: dict[int, int | None] | None = None, group: str = "live") -> None:
    async_fire_mqtt_message(hass, f"{TOPIC}/{group}", build_payload(group, load_scan() if regs is None else regs))


@pytest.fixture
async def mqtt_setup(hass: HomeAssistant, mqtt_mock) -> AsyncIterator[MockConfigEntry]:
    """MQTT entry set up, no message received yet."""
    entry = mqtt_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    yield entry


@pytest.fixture
async def mqtt_loaded(hass: HomeAssistant, mqtt_setup: MockConfigEntry) -> MockConfigEntry:
    """MQTT entry with the scan fixture received."""
    publish_scan(hass)
    await hass.async_block_till_done()
    return mqtt_setup


@pytest.fixture
async def fake_modbus(socket_enabled: None) -> AsyncIterator[FakeModbus40]:
    device = FakeModbus40()
    await device.start()
    yield device
    await device.stop()


def modbus_entry(fake: FakeModbus40, options: dict | None = None) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Heat pump",
        unique_id="modbus_tcp_0000000000000000",
        data={
            CONF_TRANSPORT: TRANSPORT_MODBUS_TCP,
            CONF_HOST: "127.0.0.1",
            CONF_PORT: fake.port,
            CONF_SLAVE: 1,
            CONF_ADDRESS_MODE: "id",
        },
        options=options or {},
    )
