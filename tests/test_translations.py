"""Translations stay in sync with the code."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from custom_components.mhi_heatpump import binary_sensor, sensor

COMPONENT = Path(__file__).parent.parent / "custom_components" / "mhi_heatpump"


def load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((COMPONENT / name).read_text())
    return data


def keys(tree: Any, prefix: str = "") -> set[str]:
    if not isinstance(tree, dict):
        return {prefix}
    return set().union(*(keys(v, f"{prefix}/{k}") for k, v in tree.items()))


def test_english_matches_strings() -> None:
    assert load("translations/en.json") == load("strings.json")


def test_polish_has_same_keys() -> None:
    assert keys(load("translations/pl.json")) == keys(load("strings.json"))


@pytest.mark.parametrize(
    ("platform", "descriptions"),
    [
        (
            "sensor",
            (
                *sensor.REGISTER_SENSORS,
                *sensor.DERIVED_SENSORS,
                sensor.HEAT_ENERGY,
                sensor.ELECTRIC_POWER,
                sensor.COP,
                sensor.COP_TODAY,
            ),
        ),
        ("binary_sensor", binary_sensor.BINARY_SENSORS),
    ],
)
def test_entity_names_translated(platform: str, descriptions: tuple[Any, ...]) -> None:
    names = load("strings.json")["entity"][platform]
    icons = load("icons.json")["entity"][platform]
    seen = set()
    for description in descriptions:
        key = description.translation_key or description.key
        assert key not in seen, f"{platform}.{key} twice"
        seen.add(key)
        assert key in names, f"{platform}.{key} has no name"
        if getattr(description, "device_class", None) is None:
            assert key in icons, f"{platform}.{key} has no icon"
        if getattr(description, "options", None):
            assert set(description.options) == set(names[key]["state"]), f"{platform}.{key} states"
    assert set(names) == seen, "translated names without an entity"


def _strings(node: Any) -> list[str]:
    if isinstance(node, dict):
        return [s for value in node.values() for s in _strings(value)]
    return [node] if isinstance(node, str) else []


@pytest.mark.parametrize("name", ["strings.json", "translations/en.json", "translations/pl.json"])
def test_no_html_in_strings(name: str) -> None:
    """hassfest rejects anything that looks like a tag."""
    assert not [s for s in _strings(load(name)) if "<" in s or ">" in s]


def test_requirements_not_pinned() -> None:
    """hassfest rejects == on packages Home Assistant also depends on."""
    manifest = json.loads((COMPONENT / "manifest.json").read_text())
    assert all("==" not in requirement for requirement in manifest["requirements"])
