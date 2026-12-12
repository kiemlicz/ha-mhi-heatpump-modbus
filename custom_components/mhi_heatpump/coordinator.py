"""Coordinator: one per config entry. Push-based for MQTT, poll-based for Modbus TCP."""

from __future__ import annotations

import logging
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api.decoder import Decoder, Value
from .api.modbus_tcp import ModbusTcpTransport
from .api.registers import BY_KEY
from .api.transport import RegisterCache, TransportError
from .const import (
    CONF_LIVE_INTERVAL,
    CONF_SHORT_CYCLE,
    DEFAULT_LIVE_INTERVAL,
    DEFAULT_SHORT_CYCLE,
    DOMAIN,
    ESTIMATE_VOLTAGE,
    MIN_LIVE_INTERVAL,
    STALE_AFTER_CYCLES,
)

_LOGGER = logging.getLogger(__name__)

type MhiConfigEntry = ConfigEntry[MhiCoordinator]

STARTS_WINDOW = timedelta(hours=1)


@dataclass(frozen=True, slots=True)
class HeatPumpData:
    """Decoded values of one moment; derived values are computed from them."""

    values: dict[str, Value]
    options: dict[str, str]
    last_update: datetime | None
    stale: bool = False
    starts_per_hour: float | None = None
    raw: dict[int, int | None] = field(default_factory=dict)

    def get(self, key: str) -> Value | None:
        return self.values.get(key)

    def option(self, key: str) -> str | None:
        return self.options.get(key)

    def on(self, key: str) -> bool | None:
        value = self.values.get(key)
        return None if value is None else bool(value)

    @property
    def compressor_running(self) -> bool | None:
        running = self.on("compressor_running")
        if running is None:
            frequency = self.get("compressor_frequency")
            return None if frequency is None else frequency > 0
        return running

    @property
    def operating_state(self) -> str | None:
        """off / heating / hot_water / defrost / standby."""
        priority = self.option("priority")
        running = self.compressor_running
        if priority is None and running is None:
            return None
        if self.option("defrost") == "active":
            return "defrost"
        if priority == "off":
            return "off"
        addition = (self.get("addition_power") or 0) > 0
        if (running or addition) and priority in ("heating", "hot_water"):
            return priority
        return "standby"

    @property
    def heat_output(self) -> float | None:
        """kW, the controller's 1 kW-resolution estimate, 0 while the compressor is off."""
        running = self.compressor_running
        if running is None:
            return None
        if not running:
            return 0.0
        value = self.get("calculated_heat_output")
        return None if value is None else float(value)

    @property
    def electric_power(self) -> float | None:
        """W, outdoor unit current x assumed voltage plus the electric addition; pumps and controller not included."""
        current = self.get("outdoor_unit_current")
        if current is None:
            return None
        addition = self.get("addition_power") or 0
        return round(float(current) * ESTIMATE_VOLTAGE + float(addition) * 1000)

    def difference(self, a: str, b: str) -> float | None:
        x, y = self.get(a), self.get(b)
        return None if x is None or y is None else round(float(x) - float(y), 1)

    @property
    def alarm(self) -> bool | None:
        codes = [self.get("alarm"), self.get("outdoor_unit_alarm")]
        if all(c is None for c in codes):
            return None
        return any(c for c in codes if c is not None)


class MhiCoordinator(DataUpdateCoordinator[HeatPumpData]):
    """Holds the transport and turns its raw registers into HeatPumpData."""

    def __init__(self, hass: HomeAssistant, entry: MhiConfigEntry, transport: RegisterCache) -> None:
        self.live_interval = max(int(entry.options.get(CONF_LIVE_INTERVAL, DEFAULT_LIVE_INTERVAL)), MIN_LIVE_INTERVAL)
        self.polling = isinstance(transport, ModbusTcpTransport)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=self.live_interval) if self.polling else None,
            always_update=True,
        )
        self.transport = transport
        self.short_cycle_starts = int(entry.options.get(CONF_SHORT_CYCLE, DEFAULT_SHORT_CYCLE))
        self._starts: deque[tuple[float, int]] = deque()
        self._was_stale = False
        self._unsubs: list[CALLBACK_TYPE] = []
        self.data = self._build()

    @property
    def stale_after(self) -> timedelta:
        return timedelta(seconds=STALE_AFTER_CYCLES * self.live_interval)

    def is_stale(self) -> bool:
        last = self.transport.last_update
        return last is None or dt_util.utcnow() - last > self.stale_after

    async def async_start(self) -> None:
        await self.transport.async_start()
        self._unsubs.append(self.transport.add_listener(self._transport_updated))
        self._unsubs.append(
            async_track_time_interval(self.hass, self._check_stale, timedelta(seconds=self.live_interval))
        )

    async def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        await self.transport.async_stop()

    @callback
    def _transport_updated(self) -> None:
        if not self.polling:
            self.async_set_updated_data(self._build())

    @callback
    def _check_stale(self, _now: datetime) -> None:
        stale = self.is_stale()
        if stale and not self._was_stale:
            _LOGGER.warning("No data from the heat pump for %s", self.stale_after)
        elif not stale and self._was_stale:
            _LOGGER.info("Heat pump data is back")
        if stale != self._was_stale:
            self._was_stale = stale
            self.async_set_updated_data(self._build())

    async def _async_update_data(self) -> HeatPumpData:
        """Modbus TCP only: one cycle of the schedule."""
        assert isinstance(self.transport, ModbusTcpTransport)
        started = time.monotonic()
        try:
            await self.transport.async_poll()
        except TransportError as err:
            if self.is_stale():
                raise UpdateFailed(str(err)) from err
            _LOGGER.debug("Read failed, keeping recent data: %s", err)
        # keep cycles live_interval apart from start to start
        elapsed = time.monotonic() - started
        self.update_interval = timedelta(seconds=max(self.live_interval - elapsed, 5))
        return self._build()

    def _build(self) -> HeatPumpData:
        raw = dict(self.transport.registers())
        decoder = Decoder(raw)
        values = decoder.values()
        options = {}
        for key, value in values.items():
            register = BY_KEY[key]
            if register.options is not None and (name := register.options.get(int(value))) is not None:
                options[key] = name
        stale = self.is_stale()
        self._was_stale = stale
        return HeatPumpData(
            values=values,
            options=options,
            last_update=self.transport.last_update,
            stale=stale,
            starts_per_hour=self._track_starts(values.get("compressor_starts")),
            raw=raw,
        )

    def _track_starts(self, starts: Value | None) -> float | None:
        """Compressor starts during the last hour; None until an hour of history exists."""
        now = time.monotonic()
        if starts is not None:
            if self._starts and int(starts) < self._starts[-1][1]:
                self._starts.clear()  # counter reset
            if not self._starts or self._starts[-1][1] != int(starts):
                self._starts.append((now, int(starts)))
        window = STARTS_WINDOW.total_seconds()
        while len(self._starts) > 1 and now - self._starts[1][0] >= window:
            self._starts.popleft()
        if not self._starts or now - self._starts[0][0] < window:
            return None
        return float(self._starts[-1][1] - self._starts[0][1])

    def diagnostics(self) -> dict[str, Any]:
        data = self.data
        return {
            "registers": {str(k): v for k, v in sorted(data.raw.items())},
            "values": data.values,
            "last_update": data.last_update.isoformat() if data.last_update else None,
            "stale": data.stale,
            "unreadable": sorted(getattr(self.transport, "unreadable", ())),
            "bad_payloads": getattr(self.transport, "bad_payloads", None),
        }
