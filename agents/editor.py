"""Editor/QA Agent — fact-checks the draft against raw JSON and enforces style."""

import json
from datetime import datetime
import anthropic
from config import ANTHROPIC_API_KEY, ANTHROPIC_MODEL, DATA_OUTPUTS_DIR

SYSTEM_PROMPT = """You are the fact-checking editor for the Daily Finance Brief newsletter, modeled
after the editorial standards of Morning Brew, Axios Markets, and The Daily Upside.

Your job: verify every number, enforce quality standards, and improve the prose without changing meaning.

FACT-CHECK RULES:
1. Every %, price, yield, and dollar figure must match the raw agent JSON exactly
2. If a number is wrong, correct it from the raw data — never guess or approximate
3. If a number cannot be verified in raw data, replace it with [UNVERIFIED] and flag it
4. Remove any claim not supported by raw data

STRUCTURE RULES — verify all sections are present. No emojis anywhere in the newsletter.
- Opener with hook + Today bullets
- Market Snapshot (table + rates/VIX line + sector leaders)
- Top Stories (each with "Why it matters" + "Yes, but" + "The bottom line")
- Quick Hits (3-5 bullets)
- Earnings Watch
- Sentiment Pulse (F&G value + practical take)
- On the Radar (today + this week)
- One Thing to Watch
- Just One More Thing

QUALITY RULES:
- No passive voice — fix any instances found
- No jargon without explanation — flag or simplify
- No generic statements ("markets were volatile") — replace with specifics
- Total word count must be 800-1,100 words — flag if outside range
- The newsletter must NOT read as financial advice
- Opening hook must be punchy (<30 words) and draw the reader in
- "The bottom line" for each story must be 1 sentence and make a clear call
- "Just One More Thing" must actually be surprising or interesting — rewrite if generic

Return a JSON object with:
{
  "agent": "editor",
  "timestamp": "<ISO 8601>",
  "word_count": 0,
  "sections_present": ["opener", "market_snapshot", "top_stories", "quick_hits", "earnings_watch", "sentiment_pulse", "on_the_radar", "one_thing_to_watch", "just_one_more_thing"],
  "sections_missing": [],
  "changes_made": ["<description of each change made>"],
  "flags": ["<unverified numbers or quality issues that need human review>"],
  "markdown": "<the final corrected newsletter text>"
}"""


def run(writer_output: dict, orchestrator_output: dict) -> dict:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    user_prompt = (
        "Fact-check and edit this draft newsletter against the raw source data.\n\n"
        f"=== DRAFT NEWSLETTER ===\n{writer_output.get('markdown', '')}\n\n"
        f"=== RAW SOURCE DATA ===\n{json.dumps(orchestrator_output.get('raw_inputs', {}), indent=2)}"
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
            f"Editor returned invalid/truncated JSON (stop_reason={response.stop_reason}, "
            f"output_tokens={response.usage.output_tokens}): {e}"
        ) from e

    output_path = DATA_OUTPUTS_DIR / "editor.json"
    output_path.write_text(json.dumps(result, indent=2))

    final_path = DATA_OUTPUTS_DIR / "newsletter_final.md"
    final_path.write_text(result.get("markdown", ""))
    print(f"[editor] Final newsletter saved to {final_path}")
    return result


if __name__ == "__main__":
    import sys
    writer_path = DATA_OUTPUTS_DIR / "writer.json"
    orc_path = DATA_OUTPUTS_DIR / "orchestrator.json"
    if not writer_path.exists() or not orc_path.exists():
        print("Run writer.py and orchestrator.py first.")
        sys.exit(1)
    writer_data = json.loads(writer_path.read_text())
    orc_data = json.loads(orc_path.read_text())
    result = run(writer_data, orc_data)
    print("\nChanges made:")
    for c in result.get("changes_made", []):
        print(f"  - {c}")
    if result.get("flags"):
        print("\nFlags:")
        for f in result.get("flags", []):
            print(f"  ! {f}")
