"""Verify sentiment_tracker returns valid structured JSON."""

import pytest
from agents.sentiment_tracker import run

REQUIRED_KEYS = {"agent", "timestamp", "fear_greed_index", "news_sentiment", "overall_sentiment", "one_line_read"}
VALID_SENTIMENTS = {"bullish", "bearish", "neutral"}
VALID_FG_LABELS = {"Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"}


def test_sentiment_tracker_schema():
    result = run()

    assert isinstance(result, dict)
    assert REQUIRED_KEYS.issubset(result.keys()), f"Missing keys: {REQUIRED_KEYS - result.keys()}"
    assert result["agent"] == "sentiment_tracker"

    fg = result["fear_greed_index"]
    assert "value" in fg
    assert "label" in fg
    assert 0 <= fg["value"] <= 100, f"F&G value out of range: {fg['value']}"
    assert fg["label"] in VALID_FG_LABELS, f"Invalid label: {fg['label']}"

    assert result["overall_sentiment"] in VALID_SENTIMENTS
    assert isinstance(result["one_line_read"], str) and len(result["one_line_read"]) > 0
