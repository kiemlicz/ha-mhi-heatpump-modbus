"""Register cache."""

from __future__ import annotations

from datetime import UTC, datetime

from custom_components.mhi_heatpump.api.transport import RegisterCache


def test_merge_and_clear() -> None:
    cache = RegisterCache()
    calls: list[int] = []
    remove = cache.add_listener(lambda: calls.append(1))
    assert cache.last_update is None
    cache.merge({40004: 45, 40013: 442})
    cache.merge({40013: None, 40014: 446}, now=datetime(2026, 1, 1, tzinfo=UTC))
    assert dict(cache.registers()) == {40004: 45, 40014: 446}
    assert cache.last_update == datetime(2026, 1, 1, tzinfo=UTC)
    assert calls == [1, 1]
    remove()
    remove()
    cache.merge({})
    assert calls == [1, 1]
