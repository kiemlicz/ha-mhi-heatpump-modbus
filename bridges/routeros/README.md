# RouterOS bridge

`mhi-heatpump-poll.rsc` reads the heat pump through a RouterOS device with an RS-485 port (`/iot modbus`, RouterOS 7)
and publishes the raw registers over MQTT in the [payload schema v1](../../README.md#mqtt-payload-schema-v1).
It only reads (function 3).

## What a run does

1. Reads the 16 **live** registers, one request each.
2. Reads the next 6 registers of the **rotation** (86 registers: settings, counters, details, versions). The position comes from the clock
   (run of the day × 6), so it needs no state between runs and a missed run doesn't break it.
3. Publishes `<baseTopic>/live` and `<baseTopic>/slow`.

32-bit registers are read as two words in one request and published under `N` and `N+1`.
A register that fails is published as `null`.
A run that finds another run of the script still going skips, so requests never overlap on the bus.
The script keeps no global variables: on RouterOS 7.25 every scheduler run starts with empty ones.

## Timing

A run is 22 requests. Measured with 21 on an RB924iR with RouterOS 7.25 (dry run, nothing published):

| Bus | Per request | Run |
|---|---|---|
| shared with another poller reading continuously | ~2.9 s | 64 s (21 requests) |
| alone (expected) | ~2.0 s | ~44 s |

Schedule it every minute **only when nothing else polls the bus**; with another poller still running, use 2 minutes (and `interval 2`) or lower `perRun`.

## Setup

1. Set up an MQTT broker entry on the router (`/iot mqtt brokers add name=mqtt-broker address=…`), and the MQTT integration in Home Assistant on the same broker.
2. Edit the settings at the top of the script: `broker`, `baseTopic`, `slave`, `perRun`, and `interval` (minutes, the same as the scheduler's).
3. Upload and install:

   ```
   /system script add name=mhi-heatpump-poll source=[/file get mhi-heatpump-poll.rsc contents]
   /system scheduler add name=mhi-heatpump-poll interval=1m on-event="/system script run mhi-heatpump-poll"
   ```

4. Check one run from a terminal first: set `dryRun` to `true`, run `/system script run mhi-heatpump-poll`, look at the two JSON lines and the run time, then set it back.

The register lists must match the integration's register map; `tests/test_bridge.py` keeps this script in step with it.
To read other registers, add them to `rotation` (and to `wide` if they are 32-bit); the integration ignores ids it does not know.
