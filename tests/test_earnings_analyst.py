"""Verify earnings_analyst returns valid structured JSON."""

import pytest
from agents.earnings_analyst import run

REQUIRED_KEYS = {"agent", "timestamp", "date", "notable_beats", "notable_misses", "earnings_theme"}


def test_earnings_analyst_schema():
    result = run()

    assert isinstance(result, dict)
    assert REQUIRED_KEYS.issubset(result.keys()), f"Missing keys: {REQUIRED_KEYS - result.keys()}"
    assert result["agent"] == "earnings_analyst"
    assert isinstance(result["notable_beats"], list)
    assert isinstance(result["notable_misses"], list)
    assert isinstance(result["earnings_theme"], str) and len(result["earnings_theme"]) > 0

    for item in result["notable_beats"] + result["notable_misses"]:
        assert "ticker" in item
        assert "company" in item
        assert "key_takeaway" in item
