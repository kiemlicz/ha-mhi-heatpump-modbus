"""MQTT payload schema v1."""

from __future__ import annotations

import pytest

from custom_components.mhi_heatpump.api.mqtt import Message, PayloadError, build_payload, parse_payload


def test_round_trip() -> None:
    payload = build_payload("live", {40004: 45, 44069: 21990, 44070: 0, 44033: None})
    assert parse_payload(payload) == Message("live", {40004: 45, 44069: 21990, 44070: 0, 44033: None})
    assert parse_payload(payload.encode()) == parse_payload(payload)


def test_group_optional() -> None:
    assert parse_payload('{"v": 1, "regs": {}}') == Message(None, {})


@pytest.mark.parametrize(
    "payload",
    [
        "not json",
        b"\xff\xfe",
        "[]",
        '{"regs": {}}',
        '{"v": 2, "regs": {}}',
        '{"v": 1, "group": 5, "regs": {}}',
        '{"v": 1, "regs": []}',
        '{"v": 1, "regs": {"9c44": 45}}',
        '{"v": 1, "regs": {"0": 45}}',
        '{"v": 1, "regs": {"70000": 45}}',
        '{"v": 1, "regs": {"40004": -1}}',
        '{"v": 1, "regs": {"40004": 65536}}',
        '{"v": 1, "regs": {"40004": 4.5}}',
        '{"v": 1, "regs": {"40004": true}}',
        '{"v": 1, "regs": {"40004": "45"}}',
    ],
)
def test_garbage_rejected(payload: str | bytes) -> None:
    with pytest.raises(PayloadError):
        parse_payload(payload)
