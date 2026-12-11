"""Nothing from a real installation in the repository: private addresses, MACs, local hostnames."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SKIP = {".png", ".jpg", ".ico", ".lock"}
# bundle and lockfiles are generated; the card source is checked instead
SKIP_FILES = {"custom_components/mhi_heatpump/www/mhi-heatpump-card.js", "card/package-lock.json", "uv.lock"}

PATTERNS = {
    "private IPv4": re.compile(
        r"(?<![\d.])(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}(?![\d.])"
    ),
    "MAC address": re.compile(r"\b[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}\b"),
    "local hostname": re.compile(r"\b[\w-]+\.(?:lan|home\.arpa|internal)\b"),
}


def tracked_files() -> list[Path]:
    """Files git would commit (tracked or not ignored)."""
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [ROOT / f for f in out.splitlines() if f and Path(f).suffix not in SKIP and f not in SKIP_FILES]


def test_finds_files() -> None:
    names = {p.relative_to(ROOT).as_posix() for p in tracked_files()}
    assert "README.md" in names
    assert "bridges/routeros/mhi-heatpump-poll.rsc" in names


@pytest.mark.parametrize("name", PATTERNS)
def test_no_private_values(name: str) -> None:
    pattern = PATTERNS[name]
    found = []
    for path in tracked_files():
        if not path.is_file():
            continue
        text = path.read_text(errors="ignore")
        found += [f"{path.relative_to(ROOT)}: {m.group(0)}" for m in pattern.finditer(text)]
    assert not found, found


def test_patterns_match() -> None:
    # built from parts so this file passes its own scan
    assert PATTERNS["private IPv4"].search("host " + ".".join(["192", "168", "1", "20"]) + " port")
    assert not PATTERNS["private IPv4"].search("192.0.2.10")
    assert PATTERNS["MAC address"].search(":".join(["aa"] * 6))
    assert PATTERNS["local hostname"].search("ha" + ".lan")
