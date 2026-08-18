"""Earnings Analyst Agent — surfaces today's notable earnings beats and misses."""

import json
from datetime import datetime
from agents.base import run_agent
from tools.web_search import TOOL_FETCH_EARNINGS_CALENDAR, TOOL_FETCH_NEWS
from config import DATA_OUTPUTS_DIR

SYSTEM_PROMPT = """You are an earnings analyst agent. Your job is to identify today's most
important earnings reports and assess beats/misses vs. estimates.

Steps:
1. Call fetch_earnings_calendar for today's date to get raw earnings data. This is a
   SCHEDULE of companies reporting today with EPS *estimates* only -- it does NOT include
   actual results, since same-day reports (especially "after-hours" ones) usually haven't
   happened yet when this runs.
2. Call fetch_news with query "earnings results today beat miss" to check whether any of
   today's scheduled companies (especially "pre-market"/BMO ones) already reported and have
   confirmed actual results with analyst commentary.
3. Cross-reference both sources to build an accurate picture.

Only include a company in notable_beats or notable_misses if you found a CONFIRMED actual
result (from news) to compare against the estimate -- never invent or estimate an eps_actual
value. It is normal and expected for notable_beats/notable_misses to be empty (e.g. early in
the day before any calls have happened) -- an empty list is a valid, correct answer, not a
failure. Put every company from the calendar that hasn't confirmed actual results yet into
upcoming_this_week instead (even if its scheduled date is today).

Identify up to 5 notable beats and up to 5 notable misses. "Notable" means the company is
widely followed (large cap, high profile) OR the beat/miss was substantial (>10% vs estimate).

Return ONLY valid JSON matching this exact schema — no prose, no markdown:
{
  "agent": "earnings_analyst",
  "timestamp": "<ISO 8601>",
  "date": "<YYYY-MM-DD>",
  "total_reports_today": 0,
  "notable_beats": [
    {
      "ticker": "<TICKER>",
      "company": "<Company Name>",
      "eps_actual": 0.0,
      "eps_estimate": 0.0,
      "eps_surprise_pct": 0.0,
      "revenue_actual_b": 0.0,
      "revenue_estimate_b": 0.0,
      "call_time": "<BMO|AMC|DMH>",
      "key_takeaway": "<1 sentence on the story>"
    }
  ],
  "notable_misses": [],
  "upcoming_this_week": [
    {"ticker": "<TICKER>", "company": "<name>", "date": "<YYYY-MM-DD>", "call_time": "<BMO|AMC>"}
  ],
  "earnings_theme": "<1-2 sentence summary of the earnings season narrative today>"
}"""

USER_PROMPT = f"Analyze today's earnings reports. Today is {datetime.utcnow().strftime('%Y-%m-%d')}."

TOOLS = [TOOL_FETCH_EARNINGS_CALENDAR, TOOL_FETCH_NEWS]


def run() -> dict:
    result = run_agent("earnings_analyst", SYSTEM_PROMPT, USER_PROMPT, TOOLS)
    output_path = DATA_OUTPUTS_DIR / "earnings_analyst.json"
    output_path.write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    import pprint
    pprint.pprint(run())
