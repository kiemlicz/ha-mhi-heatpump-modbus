#!/usr/bin/env python3
"""Local Home Assistant with this integration, Mosquitto and fake bridges, for manual testing.

  up     start the stack, onboard, add the integration, run the checks, leave it running
  check  run the checks against a running stack
  logs   follow Home Assistant's log
  down   stop and delete the stack (config volume included)

Standard library only. See dev/README.md.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEV = Path(__file__).resolve().parent
COMPOSE = ["docker", "compose", "-f", str(DEV / "compose.yaml")]
HA = f"http://127.0.0.1:{os.environ.get('HA_PORT', '8123')}"
CLIENT_ID = f"{HA}/"
# Throwaway login of the local dev instance (also in dev/README.md)
DEV_USER, DEV_PASSWORD = "dev", "dev"
DOMAIN = "mhi_heatpump"
# as seen from the Home Assistant container (dev/compose.yaml)
MQTT_ENTRY = [{"name": "Heat pump", "transport": "mqtt"}, {"topic": "heatpump/modbus", "qos": "0"}]
MODBUS_ENTRY = [
    {"name": "Heat pump TCP", "transport": "modbus_tcp"},
    {"host": "modbus", "port": 5020, "slave": 1, "address_mode": "id"},
]


class Failed(Exception):
    pass


def request(method: str, url: str, body: Any = None, token: str | None = None, form: bool = False) -> tuple[int, Any]:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    data = None
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status, raw = resp.status, resp.read()
    except urllib.error.HTTPError as err:
        status, raw = err.code, err.read()
    try:
        return status, json.loads(raw) if raw else None
    except ValueError:
        return status, raw.decode(errors="replace")


def ok(method: str, url: str, body: Any = None, token: str | None = None, form: bool = False) -> Any:
    status, data = request(method, url, body, token, form)
    if status >= 300:
        raise Failed(f"{method} {url}: HTTP {status} {data}")
    return data


def wait_for(what: str, probe: Any, seconds: float = 300) -> Any:
    deadline = time.monotonic() + seconds
    while True:
        try:
            if result := probe():
                return result
        except Exception:  # not ready yet
            pass
        if time.monotonic() > deadline:
            raise Failed(f"timed out waiting for {what}")
        time.sleep(2)


def compose(*args: str) -> None:
    subprocess.run([*COMPOSE, *args], check=True)


# Home Assistant setup


def token_from_code(code: str) -> str:
    data = ok(
        "POST",
        f"{HA}/auth/token",
        {"grant_type": "authorization_code", "code": code, "client_id": CLIENT_ID},
        form=True,
    )
    return str(data["access_token"])


def authenticate() -> str:
    status, onboarding = request("GET", f"{HA}/api/onboarding")
    # the onboarding API goes away once onboarding is complete
    steps = {s["step"]: s["done"] for s in onboarding} if status == 200 else {}
    if not steps.get("user", True):
        print("Onboarding: creating the dev user")
        data = ok(
            "POST",
            f"{HA}/api/onboarding/users",
            {"client_id": CLIENT_ID, "name": "Dev", "username": DEV_USER, "password": DEV_PASSWORD, "language": "en"},
        )
        token = token_from_code(data["auth_code"])
    else:
        flow = ok(
            "POST",
            f"{HA}/auth/login_flow",
            {"client_id": CLIENT_ID, "handler": ["homeassistant", None], "redirect_uri": CLIENT_ID},
        )
        data = ok(
            "POST",
            f"{HA}/auth/login_flow/{flow['flow_id']}",
            {"client_id": CLIENT_ID, "username": DEV_USER, "password": DEV_PASSWORD},
        )
        if data.get("type") != "create_entry":
            raise Failed(f"login failed: {data}")
        token = token_from_code(data["result"])
    for step, body in (
        ("core_config", {}),
        ("analytics", {}),
        ("integration", {"client_id": CLIENT_ID, "redirect_uri": CLIENT_ID}),
    ):
        if not steps.get(step, True):
            ok("POST", f"{HA}/api/onboarding/{step}", body, token)
    return token


def run_flow(token: str, handler: str, steps: list[dict[str, Any]]) -> dict[str, Any]:
    flow = ok("POST", f"{HA}/api/config/config_entries/flow", {"handler": handler}, token)
    result: dict[str, Any] = flow
    for step in steps:
        result = ok("POST", f"{HA}/api/config/config_entries/flow/{flow['flow_id']}", step, token)
    # progress steps (MQTT validation) finish on their own; ask again until they do
    deadline = time.monotonic() + 150
    while result.get("type") in ("progress", "progress_done") and time.monotonic() < deadline:
        time.sleep(2)
        result = ok("POST", f"{HA}/api/config/config_entries/flow/{flow['flow_id']}", {}, token)
    return result


def ensure_entries(token: str) -> list[dict[str, Any]]:
    if not ok("GET", f"{HA}/api/config/config_entries/entry?domain=mqtt", token=token):
        print("Adding the MQTT integration (mosquitto:1883)")
        broker = {"broker": "mosquitto", "port": 1883, "protocol": "5"}
        tls = {"set_client_cert": False, "set_ca_cert": "off", "tls_insecure": False, "transport": "tcp"}
        result = run_flow(token, "mqtt", [broker | {"other_settings": tls}])
        if result.get("type") != "create_entry":
            raise Failed(f"MQTT flow did not create an entry: {result}")
    titles = {e["title"] for e in ok("GET", f"{HA}/api/config/config_entries/entry?domain={DOMAIN}", token=token)}
    for steps in (MQTT_ENTRY, MODBUS_ENTRY):
        if steps[0]["name"] not in titles:
            print(f"Adding {steps[0]['name']} ({steps[0]['transport']})")
            result = run_flow(token, DOMAIN, steps)
            if result.get("type") != "create_entry":
                raise Failed(f"config flow did not create an entry: {result}")

    def loaded() -> list[dict[str, Any]] | None:
        found = ok("GET", f"{HA}/api/config/config_entries/entry?domain={DOMAIN}", token=token)
        return found if len(found) == 2 and all(e["state"] == "loaded" for e in found) else None

    return list(wait_for("both config entries to load", loaded, 60))


# Checks


def template(token: str, text: str) -> str:
    data = ok("POST", f"{HA}/api/template", {"template": text}, token)
    return data if isinstance(data, str) else json.dumps(data)  # the reply is text that may parse as JSON


def run_checks(token: str) -> None:
    results: list[tuple[str, bool, str]] = []

    def check(name: str, passed: bool, detail: str = "") -> None:
        results.append((name, passed, detail))
        print(f"  {'PASS' if passed else 'FAIL'}  {name}{f'  ({detail})' if detail else ''}")

    print("Checks")
    entries = ensure_entries(token)
    check("config entries loaded", True, ", ".join(e["title"] for e in entries))

    def entities() -> list[str]:
        found = json.loads(template(token, f"{{{{ integration_entities('{DOMAIN}') | list | tojson }}}}"))
        return found if len(found) >= 120 else []

    # the rotation brings the rest in over a few cycles
    entity_ids = wait_for("entities of both entries", entities, 240)
    check("entities created", True, f"{len(entity_ids)} entities")
    for prefix in ("sensor.heat_pump_", "sensor.heat_pump_tcp_"):
        state = template(token, f"{{{{ states('{prefix}outdoor_temperature') }}}}")
        check(f"{prefix}outdoor_temperature has a value", state not in ("unknown", "unavailable", ""), state)
    unavailable = [e for e in entity_ids if template(token, f"{{{{ states('{e}') }}}}") == "unavailable"]
    check("no unavailable entities", not unavailable, ", ".join(unavailable[:5]))
    check("not fitted sensors absent", "sensor.heat_pump_flow" not in entity_ids)

    status, body = request("GET", f"{HA}/mhi_heatpump/mhi-heatpump-card.js")
    check("card bundle served", status == 200 and "mhi-heatpump-card" in str(body), f"HTTP {status}")
    status, page = request("GET", f"{HA}/")
    check("card loaded on dashboards", "mhi-heatpump-card.js" in str(page))

    failed = [r for r in results if not r[1]]
    if failed:
        raise Failed(f"{len(failed)} of {len(results)} checks failed")
    print(f"All {len(results)} checks passed")


# Commands


def wait_ready() -> str:
    print(f"Waiting for Home Assistant at {HA} (first start takes a minute)")
    wait_for("Home Assistant", lambda: request("GET", f"{HA}/api/")[0] == 401)
    return authenticate()


def up() -> None:
    compose("up", "-d", "--pull", "missing")
    token = wait_ready()
    run_checks(token)
    print(
        f"""
Ready for manual testing:
  Home Assistant   {HA}   login {DEV_USER} / {DEV_PASSWORD}
  Logs             python3 dev/e2e.py logs
  Stop             python3 dev/e2e.py down
Code changes in custom_components/ need a restart: docker compose -f dev/compose.yaml restart homeassistant"""
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["up", "check", "logs", "down"])
    command = parser.parse_args().command
    try:
        if command == "up":
            up()
        elif command == "check":
            run_checks(wait_ready())
        elif command == "logs":
            compose("logs", "-f", "homeassistant")
        else:
            compose("down", "-v")
    except Failed as err:
        print(f"FAILED: {err}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as err:
        return err.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
