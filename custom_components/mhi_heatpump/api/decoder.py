"""Raw 16-bit words to typed values: size, sign, word order, factor, "not fitted" sentinels."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from .registers import BY_KEY, WORD_SWAP, Kind, Register

type Raw = Mapping[int, int | None]
type Value = int | float

NOT_FITTED_16 = 0x8000
NOT_FITTED_32 = (-0x8000, -0x80000000, 0xFFFF8000, 0x80000000)


def decode_value(register: Register, words: Sequence[int | None], low_word_first: bool = True) -> Value | None:
    """Decode one register from its words (in address order); None when missing, invalid or not fitted."""
    if len(words) != register.words:
        return None
    checked: list[int] = []
    for word in words:
        if word is None or not 0 <= word <= 0xFFFF:
            return None
        checked.append(word)
    kind = register.kind
    if kind.words == 1:
        word = checked[0]
        if word == NOT_FITTED_16:
            return None
        raw = _signed(word, kind)
    else:
        lo, hi = checked if low_word_first else reversed(checked)
        raw = (hi << 16) | lo
        if kind is Kind.S32 and raw & 0x80000000:
            raw -= 1 << 32
        if raw in NOT_FITTED_32:
            return None
    if register.factor == 1:
        return raw
    return round(raw / register.factor, 2)


def _signed(word: int, kind: Kind) -> int:
    if kind is Kind.S16 or (kind is Kind.S8 and word & 0x8000):
        return word - 0x10000 if word & 0x8000 else word
    if kind is Kind.S8 and word & 0x80:
        return (word & 0xFF) - 0x100
    return word


def option(register: Register, value: Value | None) -> str | None:
    """Name of an enum value; None for unknown values or non-enum registers."""
    if register.options is None or value is None:
        return None
    return register.options.get(int(value))


class Decoder:
    """Decodes a raw register cache; the word order comes from register 48852 when present."""

    def __init__(self, raw: Raw) -> None:
        self.raw = raw
        swap = raw.get(WORD_SWAP)
        # 1 (and this unit's default): low word first
        self.low_word_first = swap is None or swap != 0

    def value(self, key: str) -> Value | None:
        register = BY_KEY[key]
        return decode_value(register, [self.raw.get(a) for a in register.addresses], self.low_word_first)

    def option(self, key: str) -> str | None:
        return option(BY_KEY[key], self.value(key))

    def values(self) -> dict[str, Value]:
        """Every register with a valid value."""
        result: dict[str, Value] = {}
        for key in BY_KEY:
            value = self.value(key)
            if value is not None:
                result[key] = value
        return result
