"""MQTT transport: subscribes to `<base topic>/+` through Home Assistant's MQTT integration."""

from __future__ import annotations

import logging
from collections.abc import Callable

from homeassistant.components import mqtt
from homeassistant.core import HomeAssistant, callback

from .api.mqtt import PayloadError, parse_payload
from .api.transport import RegisterCache, TransportError

_LOGGER = logging.getLogger(__name__)


class MqttTransport:
    polling = False

    def __init__(self, hass: HomeAssistant, topic: str, qos: int = 0) -> None:
        self.cache = RegisterCache()
        self.hass = hass
        self.topic = topic.rstrip("/")
        self.qos = qos
        self.bad_payloads = 0
        self._unsubscribe: Callable[[], None] | None = None
        self._warned: set[str] = set()

    @property
    def subscription(self) -> str:
        return f"{self.topic}/+"

    async def async_start(self) -> None:
        if not await mqtt.async_wait_for_mqtt_client(self.hass):
            raise TransportError("MQTT integration is not available")
        self._unsubscribe = await mqtt.async_subscribe(
            self.hass, self.subscription, self._received, self.qos, encoding=None
        )

    async def async_stop(self) -> None:
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None

    async def async_poll(self) -> None:
        """Push transport: messages fill the cache, nothing to read on demand."""

    @callback
    def _received(self, msg: mqtt.ReceiveMessage) -> None:
        try:
            message = parse_payload(msg.payload)
        except PayloadError as err:
            self.bad_payloads += 1
            if msg.topic not in self._warned:
                self._warned.add(msg.topic)
                _LOGGER.warning("Ignoring message on %s: %s", msg.topic, err)
            return
        self._warned.discard(msg.topic)
        self.cache.merge(message.regs)
