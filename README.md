# MHI Heat Pump (RC-HY40 Modbus) for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
[![Validate](https://github.com/kiemlicz/ha-mhi-heatpump-modbus/actions/workflows/validate.yml/badge.svg)](https://github.com/kiemlicz/ha-mhi-heatpump-modbus/actions/workflows/validate.yml)
[![Tests](https://github.com/kiemlicz/ha-mhi-heatpump-modbus/actions/workflows/tests.yml/badge.svg)](https://github.com/kiemlicz/ha-mhi-heatpump-modbus/actions/workflows/tests.yml)

Home Assistant custom integration for **Mitsubishi Heavy Industries air-to-water heat pumps** (HMA-S outdoor units)
controlled by an **RC-HY40 / RC-HY40-W** with a **MODBUS40M** accessory.
The RC-HY40 shares its register map with the NIBE SMO 40, so other SMO 40 setups may work too.
It is **local only** (no cloud) and **read-only**: it never writes a register.
It comes with a dashboard card that draws the whole system.

> **Unofficial.** This project is not affiliated with, endorsed by or supported by Mitsubishi Heavy Industries or NIBE.
> Product names are used only to describe compatibility.

| Light | Dark |
|---|---|
| ![Card in light mode](docs/card-light.png) | ![Card in dark mode](docs/card-dark.png) |

## How it gets the data

The MODBUS40M is an RS-485 Modbus RTU slave. The integration reads its raw registers through one of two transports:

| Transport | How | When |
|---|---|---|
| **MQTT** | An external poller reads the registers and publishes the raw words; the integration subscribes. | The RS-485 port sits on a device that can run a script (a RouterOS router, ESPHome, Node-RED, a Pi with `mbpoll`). A [reference RouterOS script](bridges/routeros/) is included. |
| **Modbus TCP** | The integration polls a Modbus TCP gateway (RS-485 to TCP) itself. | You have a gateway and nothing else polls the bus. |

All decoding (size, sign, factor, 32-bit word order, "not fitted" values, enums) happens in the integration, so a bridge only moves words.

### What the bus allows

Measured on a real unit; these limits shape everything else:

- **One register per request.** A multi-register read returns data, but only the first value is right: the following words belong to other registers.
  32-bit values are the exception: their two words are read together.
- **About 2 s per request** on an RS-485 bridge, more when another poller shares the bus.
- So the integration and the RouterOS script read **16 live registers every cycle** (temperatures, compressor, current, priority, degree minutes, alarm…)
  plus **6 more from a rotation** over the other 86 (settings, counters, refrigerant details, versions).
  A cycle is 22 reads (~44 s); the rotation comes round in 15 cycles (~15 min at the default 60 s).

`tools/probe_blocks.py` checks another gateway for the same behaviour (read-only).

## Installation

**HACS (custom repository):** HACS → ⋮ → *Custom repositories* → add `https://github.com/kiemlicz/ha-mhi-heatpump-modbus` as *Integration*,
install **MHI Heat Pump (RC-HY40 Modbus)**, restart Home Assistant.

**Manual:** download `mhi_heatpump.zip` from the [latest release](https://github.com/kiemlicz/ha-mhi-heatpump-modbus/releases),
unpack it into `config/custom_components/mhi_heatpump/`, restart Home Assistant.

Requires Home Assistant 2026.12 or newer. The MQTT transport needs the MQTT integration set up first.

## Configuration

*Settings → Devices & services → Add integration → MHI Heat Pump (RC-HY40 Modbus)*, give the heat pump a name and pick the transport.

**MQTT:** the base topic the bridge publishes under (for example `heatpump/modbus`, the bridge publishes `heatpump/modbus/live` and `heatpump/modbus/slow`) and the QoS.
The flow waits up to 2 minutes for a valid message before it creates the entry.

**Modbus TCP:** host and port of the gateway, slave address (1), and the address mode:
`id` sends register 40004 as address 40004 (what the MODBUS40M expects on the gateways tested), `id-40001` sends it as 3.
The flow reads registers 40004 and 48852 to check the settings.
**Do not poll the bus from two places at once**: requests collide, each one takes ~2 s.

The unique id is a hash of the name and the endpoint, so no address or topic appears in it. *Reconfigure* changes the topic or the gateway.

### Options

| Option | Default | Notes |
|---|---|---|
| Live values interval | 60 s (min 30 s) | Modbus TCP: time between cycle starts. Both: data counts as stale after 3 intervals without an update. |
| Rotation interval | 900 s (min 300 s) | Modbus TCP only: the rotation comes round within this time; it sets how many rotation registers each cycle reads. |
| Heat pump electric power sensor | none | Your meter for the heat pump, W or kW. Enables the instant COP estimate; the card shows it next to the unit's own estimate. |
| Heat pump electric energy sensor | none | Enables the daily COP estimate. kWh or Wh. |
| Short cycling: starts per hour | 3 | Threshold of the *Compressor short cycling* problem sensor. |
| Extra diagnostic entities | off | Raw relay bits, SG Ready, the hot water comfort accessory. |

## MQTT payload schema (v1)

One JSON object per message, on `<base topic>/<group>`:

```json
{"v": 1, "group": "live", "regs": {"40004": 45, "43005": 64847, "44069": 21990, "44070": 0, "44033": null}}
```

- `v`: schema version, must be `1`. `group`: free text (the integration merges every message), `live` and `slow` by convention.
- `regs`: keys are **decimal register ids** as strings (the ids of the MHI parameter list, 40004 = BT1 outdoor temperature);
  values are the **raw unsigned 16-bit words** (0-65535) exactly as read, or `null` when the read failed (the integration then clears that value).
- 32-bit registers (compressor starts and hours, electric addition hours, energy meters) are published as **both words**, under `N` and `N+1`, in the order the unit sends them.
  Register 48852 (word swap, 1 = low word first) tells the integration the order; publish it (it is first in the rotation).
- Do not scale, sign or convert: `-3.3 °C` is published as `65503`, a missing sensor as `32768`.

Any bridge that follows this works: see [bridges/routeros](bridges/routeros/) for a complete example and the register lists.

## Entities

Entities appear once their register has delivered a valid value, so sensors that are **not fitted** on your unit (it answers 32768) never show up:
on the development unit there is no flow meter (BF1), no room sensor (BT50), no external return BT3 (40012).
With MQTT or the rotation, entities for slow registers appear over the first ~15 minutes.

**Sensors:** outdoor temperature (BT1) with the controller's filtered and 1 h / 24 h averages; hot water top (BT7) and charging (BT6);
heating supply (BT25) and return (BT71); supply after the additional heat (BT63); calculated supply temperature;
degree minutes; priority; condenser out (BT12) and return (BT3); hot gas (BT14), liquid line (BT15), suction (BT17); evaporator (BT16, BT16-2);
outdoor unit air temperature (BT28); compressor frequency (actual, target, calculated); high and low pressure; inverter temperature;
outdoor fan speed **step** (not rpm); outdoor unit current (unit not documented, assumed A); charge pump speed (GP12);
defrost state; electric addition power and steps; compressor starts and operating hours (total and hot water); electric addition hours;
settings (operating mode, heat curve and offset, min / max supply, hot water mode and its start / stop temperatures, temporary lux,
stop temperatures, degree minute thresholds, pump mode); installation data and versions as diagnostics.

**Derived:** operating state (off / heating / hot water / defrost / standby); heat output; heat energy (kWh, integrated);
temperature lift (BT12 − BT1, condenser out over outdoor air); condenser ΔT (BT12 − BT3); compressor starts per hour; electric power estimate (see below); COP and daily COP estimates (with the options above).

**Binary sensors:** compressor, heating supply pump (GP10), defrosting, freeze protection, extra additional heat, silent mode, holiday,
heating / additional heat / hot water allowed, frequency limit.
**Problems:** alarm (register 45001 or the outdoor unit's 44075 not 0), outdoor unit protection (44702 not 0),
data stale, compressor short cycling.

Accessories that read 0 when absent (BE1-BE3 current sensors, external energy meters) are created as disabled diagnostics.

### Heat output, electric power and COP: estimates

There is no flow meter on most of these installations, so the heat output is the **controller's own estimate** (register 44706)
in **1 kW steps**, counted only while the compressor runs. Heat energy integrates it.
The COP is that estimate divided by the electric power from the sensor you pick (shown only while the compressor runs and above 300 W);
the daily COP divides today's heat energy by today's electric energy.
Treat both as trends.

The unit reports no electric power. *Electric power (estimate)* is the outdoor unit current (44866) × 230 V plus the electric heater's power (43084):
it assumes a single-phase outdoor unit and a power factor of 1 and leaves out the pumps and the controller,
so expect it to read lower than a meter, by a varying amount. When you set your meter in the options, the card shows the meter's reading
with this estimate beside it (*1.42 kW unit 1.20*), so you can see how far apart they are; the COP always uses the meter.

For a reference, myUplink's energy log (not available over Modbus) shows the controller's own yearly kWh used / produced.

## Dashboard card

The card is bundled and loaded by the integration: add **MHI Heat Pump** from the card picker, no resource needed.
It draws an original schematic, left to right: outdoor unit (fan speed, compressor, pressures), the refrigerant circuit (hot gas, liquid, lift),
the hydro module (state, priority, degree minutes, condenser temperatures, charge pump, electric heater),
the diverting valve with the active path, the buffer tank with the floor circuit and its pump, and the hot water tank with its start / stop marks.
The header shows electric power: your meter with the unit's estimate beside it, or the estimate alone (≈) without a meter.
Values not present on the unit are hidden. Flows animate while running (unless *reduce motion* is on). Tap any value for its history.

```yaml
type: custom:mhi-heatpump-card
device_id: <optional, the first heat pump otherwise>
title: Heat pump        # optional
compact: false          # fewer details
entities:               # optional overrides, role: entity_id
  cop: sensor.my_own_cop
  power_meter: sensor.my_meter   # normally taken from the power sensor option
```

The card follows the theme (light / dark) and the user's language (English, Polish).

## Development

```bash
uv sync --group dev
uv run pytest                     # unit and Home Assistant tests
uv run ruff check . && uv run ruff format --check . && uv run mypy
cd card && npm ci && npm run check   # card typecheck, tests, build (the bundle in custom_components/mhi_heatpump/www/ is committed)
python3 dev/e2e.py up             # Home Assistant + Mosquitto + fake bridges in Docker, see dev/README.md
```

The register map (`custom_components/mhi_heatpump/api/registers.py`) cites MHI document E-TC-T21004 (MODBUS40M parameter list, database 8310).
The document itself is not part of this repository.

## License

MIT
