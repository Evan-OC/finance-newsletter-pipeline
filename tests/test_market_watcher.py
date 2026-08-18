"""Verify market_watcher returns valid structured JSON."""

import pytest
from agents.market_watcher import run

REQUIRED_KEYS = {"agent", "timestamp", "indices", "sectors", "summary"}
INDEX_KEYS = {"price", "change", "change_pct", "volume"}
EXPECTED_INDICES = {"SPY", "QQQ", "DIA", "IWM"}


def test_market_watcher_schema():
    result = run()

    assert isinstance(result, dict)
    assert REQUIRED_KEYS.issubset(result.keys()), f"Missing keys: {REQUIRED_KEYS - result.keys()}"
    assert result["agent"] == "market_watcher"

    indices = result["indices"]
    assert isinstance(indices, dict)
    assert EXPECTED_INDICES.issubset(indices.keys()), f"Missing indices: {EXPECTED_INDICES - indices.keys()}"

    for ticker, data in indices.items():
        missing = INDEX_KEYS - data.keys()
        assert not missing, f"{ticker} missing keys: {missing}"
        assert isinstance(data["price"], (int, float)) and data["price"] > 0

    summary = result["summary"]
    assert "market_theme" in summary
    assert isinstance(summary["market_theme"], str) and len(summary["market_theme"]) > 0
