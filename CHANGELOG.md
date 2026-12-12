# Changelog

## 0.0.4 (2026-12-12)

- Temperature lift is condenser out (BT12) minus outdoor air (BT1). It used suction (BT17), a rotation register
  up to 15 minutes older than BT12, which gave meaningless values.
- Room temperature (BT50) and its average are no longer read: the rotation is 86 registers.

## 0.0.3 (2026-12-12)

- RouterOS script keeps no global variables: on RouterOS 7.25 every scheduler run starts with empty ones,
  so the rotation never advanced and the busy lock did nothing. The rotation position now comes from the clock
  (new `interval` setting, minutes), and the lock from the running script jobs.
- Manifest category (`climate.heat_pumps_air_conditioning`); CI actions moved off Node 20.

## 0.0.2 (2026-12-12)

Initial release. Read-only.

- Register map of the RC-HY40 with MODBUS40M (E-TC-T21004, database 8310) and a decoder: S8/S16/U32/S32, factors, 32-bit word order from register 48852,
  "not fitted" values, enums.
- Two transports behind one interface: MQTT (payload schema v1, from an external poller) and Modbus TCP (polling a gateway).
- Read schedule for a bus that answers one register per request at ~2 s: 16 live registers every cycle plus a rotation over the rest.
- Reference RouterOS poller script; `tools/probe_blocks.py` to check a gateway's multi-register reads.
- Config flow with validation for both transports, reconfigure, options (intervals, COP sensors, short-cycle threshold, extra diagnostics),
  redacted diagnostics; English and Polish.
- Sensors and binary sensors created only for registers the unit answers; derived operating state, heat output and energy, temperature lift,
  condenser ΔT, electric power estimate (shown next to the user's meter on the card), COP estimates; problem sensors for alarms, outdoor unit protection, stale data and short cycling.
- `mhi-heatpump-card` dashboard card bundled with the integration.
