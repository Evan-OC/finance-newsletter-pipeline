"""Orchestrator Agent — merges the 4 specialist outputs and decides newsletter structure."""

import json
from datetime import datetime
import concurrent.futures
import anthropic
from config import ANTHROPIC_API_KEY, ANTHROPIC_MODEL, DATA_OUTPUTS_DIR

import agents.news_aggregator as news_agent
import agents.market_watcher as market_agent
import agents.earnings_analyst as earnings_agent
import agents.sentiment_tracker as sentiment_agent


def _run_specialists() -> dict:
    """Run all 4 specialist agents in parallel and return their outputs."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = {
            "news": executor.submit(news_agent.run),
            "market": executor.submit(market_agent.run),
            "earnings": executor.submit(earnings_agent.run),
            "sentiment": executor.submit(sentiment_agent.run),
        }
        results = {}
        for key, fut in futures.items():
            try:
                results[key] = fut.result(timeout=120)
            except Exception as e:
                results[key] = {"error": str(e), "agent": key}
    return results


SYSTEM_PROMPT = """You are the orchestrator for a daily finance newsletter pipeline modeled after
Morning Brew, Axios Markets, and The Daily Upside — the top finance newsletters in the world.

You receive structured JSON from 4 specialist agents and must make editorial decisions:
1. Craft a punchy opening hook that teases the day's biggest story (<30 words, draws reader in)
2. Select 3 story teasers for the "Today's brief" bullets
3. Rank the top 3-5 stories by market impact + reader interest (score 1-10)
4. Curate 3-5 "Quick Hits" — minor stories too small for deep dives but worth a sentence
5. Identify today's and this week's key economic calendar items from the news data
6. Set the "One Thing to Watch" with structural (3-5 year) context
7. Write a "Just One More Thing" — a surprising stat, historical parallel, or quote
8. Assess whether the earnings narrative is bullish/bearish/mixed

Do NOT rewrite any numbers — your job is selection, framing, and structure decisions only.

Return ONLY valid JSON matching this exact schema:
{
  "orchestrator": true,
  "timestamp": "<ISO 8601>",
  "date": "<YYYY-MM-DD>",
  "newsletter_structure": {
    "opener": {
      "hook": "<punchy 1-2 sentence hook teasing the day's biggest story — conversational, not stiff>",
      "today_teasers": ["<story teaser 1>", "<story teaser 2>", "<story teaser 3>"]
    },
    "market_snapshot": {
      "lead_index": "<SPY|QQQ|DIA|IWM — whichever tells the best story today>",
      "risk_tone": "<risk-on|risk-off|mixed>",
      "headline_theme": "<1 sentence characterizing today's market>",
      "indices_to_feature": ["SPY", "QQQ", "DIA", "IWM"],
      "notable_sectors": ["<best sector ticker>", "<worst sector ticker>"],
      "rates_note": "<1 sentence on what yields/VIX are doing and why it matters>"
    },
    "top_stories": [
      {
        "rank": 1,
        "story_ref": "<exact headline from news agent>",
        "importance_score": 0,
        "why_it_matters": "<1-2 sentences on market/economic significance>",
        "yes_but": "<counterpoint or key risk to the main read>",
        "bottom_line": "<1 sentence conclusion>"
      }
    ],
    "quick_hits": [
      {"ticker_or_topic": "<TICKER or TOPIC>", "one_liner": "<1 sentence, specific numbers>"}
    ],
    "earnings_watch": {
      "feature_beats": ["<ticker>"],
      "feature_misses": ["<ticker>"],
      "narrative": "<earnings season theme>",
      "market_reaction_summary": "<1 sentence on how stocks reacted>"
    },
    "sentiment_pulse": {
      "fg_value": 0,
      "fg_label": "<Extreme Fear|Fear|Neutral|Greed|Extreme Greed>",
      "fg_trend": "<improving|deteriorating|stable>",
      "overall_read": "<1 sentence practical take on what this sentiment means for investors>"
    },
    "on_the_radar": {
      "today": ["<economic release or event today>"],
      "this_week": ["<upcoming catalyst this week>", "<upcoming catalyst this week>"]
    },
    "one_thing_to_watch": {
      "topic": "<topic>",
      "structural_context": "<2-3 sentences grounding this in a 3-5 year trend or structural shift>",
      "what_to_look_for": "<specific data point, price level, or trigger to watch>",
      "timeline": "<when this comes to a head>"
    },
    "just_one_more_thing": {
      "type": "<stat|history|quote|fun_fact>",
      "content": "<the surprising item — specific number or quote>",
      "context": "<1-2 sentences making it interesting>"
    }
  },
  "raw_inputs": {}
}"""


def run() -> dict:
    print("[orchestrator] Running 4 specialist agents in parallel...")
    specialist_data = _run_specialists()

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    user_prompt = (
        f"Here are today's specialist agent outputs. Orchestrate the newsletter structure.\n\n"
        f"{json.dumps(specialist_data, indent=2)}"
    )

    response = client.messages.create(
        model=ANTHROPIC_MODEL,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    text = response.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]

    try:
        result = json.loads(text.strip())
    except json.JSONDecodeError as e:
        raise RuntimeError(
            f"Orchestrator returned invalid/truncated JSON (stop_reason={response.stop_reason}, "
            f"output_tokens={response.usage.output_tokens}): {e}"
        ) from e
    result["raw_inputs"] = specialist_data

    output_path = DATA_OUTPUTS_DIR / "orchestrator.json"
    output_path.write_text(json.dumps(result, indent=2))
    print(f"[orchestrator] Done. Output saved to {output_path}")
    return result


if __name__ == "__main__":
    import pprint
    pprint.pprint(run())
