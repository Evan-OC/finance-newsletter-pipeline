"""Verify news_aggregator returns valid structured JSON."""

import pytest
from agents.news_aggregator import run

REQUIRED_KEYS = {"agent", "timestamp", "stories"}
STORY_KEYS = {"rank", "headline", "source", "url", "summary", "category", "market_impact"}
VALID_CATEGORIES = {"macro", "equity", "crypto", "commodities", "rates"}
VALID_IMPACTS = {"high", "medium", "low"}


def test_news_aggregator_schema():
    result = run()

    assert isinstance(result, dict), "Result must be a dict"
    assert REQUIRED_KEYS.issubset(result.keys()), f"Missing keys: {REQUIRED_KEYS - result.keys()}"
    assert result["agent"] == "news_aggregator"
    assert isinstance(result["stories"], list)
    assert len(result["stories"]) > 0, "Must return at least one story"

    for story in result["stories"]:
        missing = STORY_KEYS - story.keys()
        assert not missing, f"Story missing keys: {missing}"
        assert story["category"] in VALID_CATEGORIES, f"Invalid category: {story['category']}"
        assert story["market_impact"] in VALID_IMPACTS, f"Invalid impact: {story['market_impact']}"
        assert isinstance(story["headline"], str) and len(story["headline"]) > 0
