"""Raw words to values."""

from __future__ import annotations

import pytest

from custom_components.mhi_heatpump.api.decoder import Decoder, decode_value, option
from custom_components.mhi_heatpump.api.registers import BY_ID, BY_KEY, REGISTERS, Kind, Register


def reg(kind: Kind, factor: int = 1) -> Register:
    return Register(1, "x", kind, factor)


@pytest.mark.parametrize(
    ("kind", "factor", "words", "expected"),
    [
        (Kind.S16, 10, (45,), 4.5),
        (Kind.S16, 10, (65503,), -3.3),
        (Kind.S16, 1, (65476,), -60),
        (Kind.S16, 100, (125,), 1.25),
        (Kind.U16, 1, (40000,), 40000),
        (Kind.U8, 1, (69,), 69),
        (Kind.S8, 1, (4,), 4),
        (Kind.S8, 1, (65526,), -10),  # sign-extended
        (Kind.S8, 1, (0xF6,), -10),  # not sign-extended
        (Kind.U32, 1, (21990, 0), 21990),
        (Kind.U32, 1, (0x86A0, 0x0001), 100000),
        (Kind.S32, 10, (217, 0), 21.7),
        (Kind.S32, 10, (0xFFFF, 0xFFFF), -0.1),
    ],
)
def test_decode(kind: Kind, factor: int, words: tuple[int, ...], expected: float) -> None:
    assert decode_value(reg(kind, factor), words) == pytest.approx(expected)


def test_integers_stay_integers() -> None:
    assert isinstance(decode_value(reg(Kind.U32), (5, 0)), int)
    assert isinstance(decode_value(reg(Kind.S16, 10), (50,)), float)


def test_high_word_first() -> None:
    assert decode_value(reg(Kind.U32), (0x0001, 0x86A0), low_word_first=False) == 100000


@pytest.mark.parametrize(
    ("kind", "words"),
    [
        (Kind.S16, (32768,)),
        (Kind.U8, (32768,)),
        (Kind.U16, (32768,)),
        (Kind.S32, (32768, 65535)),
        (Kind.U32, (32768, 65535)),
        (Kind.S32, (0, 32768)),
        (Kind.S16, (None,)),
        (Kind.U32, (5, None)),
        (Kind.U32, (5,)),
    ],
)
def test_not_fitted_is_none(kind: Kind, words: tuple[int | None, ...]) -> None:
    assert decode_value(reg(kind), words) is None


def test_garbage_word_is_none() -> None:
    assert decode_value(reg(Kind.U16), (70000,)) is None
    assert decode_value(reg(Kind.U16), (-1,)) is None


def test_option() -> None:
    priority = BY_KEY["priority"]
    assert option(priority, 30) == "heating"
    assert option(priority, 99) is None
    assert option(priority, None) is None
    assert option(BY_KEY["outdoor_temperature"], 4.5) is None


def test_decoder_follows_word_swap() -> None:
    raw = {44069: 0x0001, 44070: 0x86A0, 48852: 0}
    assert Decoder(raw).value("compressor_starts") == 0x000186A0 and Decoder(raw).low_word_first is False
    raw[48852] = 1
    assert Decoder(raw).value("compressor_starts") == 0x86A00001
    del raw[48852]
    assert Decoder(raw).low_word_first is True  # this unit's default


def test_scan_fixture(scan: dict[int, int | None]) -> None:
    d = Decoder(scan)
    expected = {
        "outdoor_temperature": 4.5,
        "degree_minutes": -68.9,
        "suction": -3.3,
        "compressor_starts": 21990,
        "compressor_operating_time": 13336,
        "addition_operating_time": 21.7,
        "high_pressure": 18.4,
        "outdoor_unit_current": 5.2,
        "fan_speed_step": 4,
        "stop_temperature_addition": -5.0,
        "dimensioning_outdoor_temperature": -15.0,
        "dm_start_heating": -60,
        "addition_power": 0.0,
        "software_version": 9728,
    }
    for key, value in expected.items():
        assert d.value(key) == pytest.approx(value), key
    assert d.option("priority") == "heating"
    assert d.option("hot_water_mode") == "normal"
    for key in ("return_temperature", "room_temperature", "flow", "outdoor_temperature_average_24h"):
        assert d.value(key) is None, key


def test_every_register_in_fixture_decodes(scan: dict[int, int | None]) -> None:
    d = Decoder(scan)
    for r in REGISTERS:
        if all(a in scan for a in r.addresses):
            value = d.value(r.key)
            if r.options and value is not None:
                assert d.option(r.key) is not None, r.key


def test_unknown_key() -> None:
    with pytest.raises(KeyError):
        Decoder({}).value("nope")


def test_values_snapshot(scan: dict[int, int | None]) -> None:
    values = Decoder(scan).values()
    assert values["outdoor_temperature"] == 4.5
    assert "flow" not in values  # not fitted
    assert set(values) <= set(BY_KEY)
    assert all(BY_ID[r.id] is r for r in REGISTERS)
