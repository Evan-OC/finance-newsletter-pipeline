"""Sentiment Tracker Agent — gauges market sentiment via Fear & Greed and news tone."""

import json
from datetime import datetime
from agents.base import run_agent
from tools.web_search import TOOL_FETCH_FEAR_GREED, TOOL_FETCH_NEWS
from config import DATA_OUTPUTS_DIR

SYSTEM_PROMPT = """You are a market sentiment analyst. Gauge the current emotional state of
financial markets by combining the CNN Fear & Greed index with news tone analysis.

Steps:
1. Call fetch_fear_greed to get the current index value and label
2. Call fetch_news with "market sentiment investor fear greed" to understand narrative sentiment
3. Call fetch_news with "retail investor options trading bullish bearish" for positioning data
4. Call fetch_news with "crypto bitcoin sentiment" for crypto market mood

Synthesize all signals into an overall sentiment reading.

Fear & Greed scale: 0-24 Extreme Fear, 25-44 Fear, 45-55 Neutral, 56-74 Greed, 75-100 Extreme Greed

Return ONLY valid JSON matching this exact schema — no prose, no markdown:
{
  "agent": "sentiment_tracker",
  "timestamp": "<ISO 8601>",
  "fear_greed_index": {
    "value": 0,
    "label": "<Extreme Fear|Fear|Neutral|Greed|Extreme Greed>",
    "previous_close": 0,
    "one_week_ago": 0,
    "trend": "<improving|deteriorating|stable>"
  },
  "news_sentiment": {
    "tone": "<bullish|bearish|neutral|mixed>",
    "dominant_themes": ["<theme1>", "<theme2>", "<theme3>"],
    "notable_concerns": ["<concern1>", "<concern2>"]
  },
  "overall_sentiment": "<bullish|bearish|neutral>",
  "sentiment_score": 0,
  "one_line_read": "<One sentence capturing the market's emotional state today>"
}"""

USER_PROMPT = f"Assess current market sentiment across all signals. Today is {datetime.utcnow().strftime('%Y-%m-%d')}."

TOOLS = [TOOL_FETCH_FEAR_GREED, TOOL_FETCH_NEWS]


def run() -> dict:
    result = run_agent("sentiment_tracker", SYSTEM_PROMPT, USER_PROMPT, TOOLS)
    output_path = DATA_OUTPUTS_DIR / "sentiment_tracker.json"
    output_path.write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    import pprint
    pprint.pprint(run())
