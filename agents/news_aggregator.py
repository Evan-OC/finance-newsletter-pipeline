"""News Aggregator Agent — fetches and ranks top financial stories of the day."""

import json
from datetime import datetime
from agents.base import run_agent
from tools.web_search import TOOL_FETCH_NEWS
from config import DATA_OUTPUTS_DIR

SYSTEM_PROMPT = """You are a financial news aggregator agent. Your job is to find the most important
financial and economic news stories from the past 24 hours AND surface today's economic calendar.

Use the fetch_news tool multiple times with different queries. NewsAPI treats space-separated
words in a query as a strict AND (every word must appear in the article) — always join
alternative terms with "OR" and avoid filler words like "today", or the search will be too
narrow and return zero results:
1. "S&P 500 OR Nasdaq OR stock market" — market-moving headline stories
2. "Federal Reserve OR interest rates" — macro/rates news
3. "earnings report OR quarterly earnings" — earnings news
4. "CPI OR inflation OR jobs report" — economic releases
5. "bitcoin OR ethereum OR cryptocurrency" — crypto
6. "oil prices OR gold OR energy commodities" — commodities
7. "economic calendar OR Fed speech OR CPI report" — calendar items

After collecting articles, do two things:

A) Select the 8 most important unique stories, ranked by market impact.

B) Extract any mentions of upcoming economic data releases, Fed speaker events, or key catalysts
   for today and this week (e.g., CPI tomorrow, jobs report Friday, Powell speaks Thursday).

Return ONLY valid JSON matching this exact schema — no prose, no markdown:
{
  "agent": "news_aggregator",
  "timestamp": "<ISO 8601>",
  "stories": [
    {
      "rank": 1,
      "headline": "<headline text>",
      "source": "<publication name>",
      "url": "<url>",
      "published_at": "<ISO 8601>",
      "summary": "<2-3 sentence summary with analysis of why it matters>",
      "category": "<macro|equity|crypto|commodities|rates|geopolitical>",
      "market_impact": "<high|medium|low>",
      "quick_hit_eligible": true
    }
  ],
  "economic_calendar": {
    "today": ["<event description, e.g. 'CPI report 8:30am ET'>"],
    "this_week": ["<event>", "<event>"]
  }
}"""

USER_PROMPT = f"Aggregate today's top financial news stories. Today is {datetime.utcnow().strftime('%Y-%m-%d')}."

TOOLS = [TOOL_FETCH_NEWS]


def run() -> dict:
    result = run_agent("news_aggregator", SYSTEM_PROMPT, USER_PROMPT, TOOLS)
    output_path = DATA_OUTPUTS_DIR / "news_aggregator.json"
    output_path.write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    import pprint
    pprint.pprint(run())
