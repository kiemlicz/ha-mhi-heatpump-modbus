"""Shared fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def load_scan() -> dict[int, int | None]:
    data = json.loads((FIXTURES / "rc_hy40_scan.json").read_text())
    return {int(k): v for k, v in data["regs"].items()}


@pytest.fixture
def scan() -> dict[int, int | None]:
    """Raw words read from a real unit (no private data: register values only)."""
    return load_scan()
