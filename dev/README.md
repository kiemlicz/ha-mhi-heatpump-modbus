# Local test environment

A throwaway Home Assistant in Docker with this integration mounted from the repository, plus:

- **mosquitto**: an MQTT broker without authentication;
- **publisher**: a fake bridge (`tests/fake_publisher.py`) that publishes the scan fixture like the RouterOS script, every 15 s, with drifting values;
- **modbus**: a fake MODBUS40M behind a Modbus TCP gateway (`tests/fake_modbus40.py`), with drifting values.

Nothing here touches a real unit. Requires Docker with Compose and any `python3` (the script uses only the standard library).

## Quick start

```bash
python3 dev/e2e.py up      # start, onboard, add MQTT and both heat pump entries, run the checks, leave it running
```

Then open <http://127.0.0.1:8123> and log in as `dev` / `dev`.
The sidebar has an **MHI heat pump** dashboard (YAML mode) with the card and the problem sensors.
Two devices exist: *Heat pump* (MQTT, topic `heatpump/modbus`) and *Heat pump TCP* (Modbus TCP at `modbus:5020`).

| Command | What it does |
|---|---|
| `python3 dev/e2e.py up` | Starts the stack (idempotent), creates the dev user on first start, adds the entries if missing, runs the checks |
| `python3 dev/e2e.py check` | Only the checks: entries loaded, entities created and available, not-fitted sensors absent, card served and loaded |
| `python3 dev/e2e.py logs` | Follows Home Assistant's log (`custom_components.mhi_heatpump` at debug) |
| `python3 dev/e2e.py down` | Stops the stack and **deletes** its config volume: the next `up` starts from scratch |

Environment overrides: `HA_VERSION` (image tag, default `stable`), `HA_PORT` (8123), `MQTT_PORT` (11883), `MODBUS_PORT` (15020), `PUBLISH_INTERVAL` (15), `TZ`.

## Driving it

Publish your own messages to the broker from the host, for example a sensor that appears (BF1 flow 12.5 l/min) or an alarm:

```bash
docker compose -f dev/compose.yaml exec mosquitto mosquitto_pub -t heatpump/modbus/test -m '{"v":1,"regs":{"40072":125}}'
docker compose -f dev/compose.yaml exec mosquitto mosquitto_pub -t heatpump/modbus/test -m '{"v":1,"regs":{"45001":162}}'
docker compose -f dev/compose.yaml stop publisher   # data goes stale after 3 live intervals
```

The publisher overwrites live registers on its next cycle. The COP options can use the template sensor `sensor.heat_pump_electric_power`.

## Working on the code

The integration is bind-mounted read-only, so edits are live after a restart:

```bash
docker compose -f dev/compose.yaml restart homeassistant
```

Card changes need `cd card && npm run build` first (it writes the bundle into `custom_components/mhi_heatpump/www/`), then a browser refresh.
`card/preview/index.html` renders the card with fixture values without Home Assistant (`python3 -m http.server` in the repo root, open `/card/preview/`).
