"""Writer Agent — drafts the newsletter prose from the orchestrator's structured plan."""

import json
from datetime import datetime
import anthropic
from config import ANTHROPIC_API_KEY, ANTHROPIC_MODEL, DATA_OUTPUTS_DIR

SYSTEM_PROMPT = """You are the writer for the "Daily Finance Brief," a daily newsletter modeled after
the best elements of Morning Brew (4M subscribers), Axios Markets, and The Daily Upside (1M subscribers).

VOICE: Smart, direct, slightly irreverent — like the sharpest person in the room who also happens
to be fun to talk to. No passive voice. No jargon without explanation. Short sentences. Active verbs.
Write like you're texting a friend who works in finance, not like you're filing a report.

DATA RULES: Every number must come from the orchestrator JSON. Never invent or approximate.
If data is missing, write around it — don't hallucinate.

TARGET: 800-1,100 words. Under 5 minutes to read. Scannable sections.

EXACT FORMAT TO FOLLOW — produce this structure, no deviations. No emojis anywhere.

---
**Daily Finance Brief** | [WEEKDAY, MONTH DD, YYYY]

[OPENING HOOK — 1-2 punchy sentences. Tease the day's biggest story. Make the reader need to keep going.]

**Today:** [bullet 1] · [bullet 2] · [bullet 3]

---

## Market Snapshot

| | Price | Change |
|---|---|---|
| **S&P 500** (SPY) | $X.XX | +/-X.X% |
| **Nasdaq** (QQQ) | $X.XX | +/-X.X% |
| **Dow** (DIA) | $X.XX | +/-X.X% |
| **Russell 2K** (IWM) | $X.XX | +/-X.X% |

*Prices as of prior close · Data via yfinance*

**Rates & Volatility:** 10Y yield X.XX% ([up/down] X bps) · VIX at XX.X ([calm/elevated/fearful])

**Best sector:** [Sector Name] ([ticker] +X.X%) · **Worst:** [Sector Name] ([ticker] X.X%)

[1-2 sentence market theme — what story do the numbers tell together? Risk-on/off? Who's winning?]

---

## Top Stories

### [HEADLINE — TITLE CASE, PUNCHY]

[Story body — 3-5 sentences. Original analysis. Not just a summary — explain WHY this matters and what it changes. Ground it in context.]

**Why it matters:** [1-2 sentences on market/economic significance — specific, not generic]

**Yes, but:** [Honest counterpoint. What's the bear case or the risk to this read?]

**The bottom line:** [1 sentence conclusion. Bold call.]

[Repeat the above block for each top story — 3-5 total]

---

## Quick Hits

- **[TICKER or TOPIC]** — [1 sentence. Specific numbers. No fluff.]
- **[TICKER or TOPIC]** — [1 sentence. Specific numbers. No fluff.]
- **[TICKER or TOPIC]** — [1 sentence. Specific numbers. No fluff.]
[3-5 bullets total]

---

## Earnings Watch

[For each featured company: **Company (TICKER)** beat/missed estimates — EPS actual vs. $X.XX estimate; revenue $XXB vs. $XXB expected. Stock [up/down] X% after hours. 1 sentence takeaway. Repeat per company.]

[If no earnings today: "Light on earnings today — next up: [company] reports [day]."]

---

## Sentiment Pulse

**Fear & Greed Index: [VALUE] — [LABEL]** *(was [PREV_VALUE] a week ago — [trend])*

[2-3 sentences on what this sentiment reading means practically. Not just describing the number — what should an investor think or do differently because of it? What's driving the sentiment?]

---

## On the Radar

**Today:** [economic data releases, Fed speakers, key events — or "No major data today"]

**This week:** [2-3 upcoming catalysts with day of week]

---

## One Thing to Watch

**[TOPIC IN BOLD]**

[4-5 sentences. This is the structural deep-dive. Ground the topic in its 3-5 year trend. What's changed? What's the market missing? What specific number, data release, or price level will tell us which way this breaks? When does it matter?]

---

## Just One More Thing

[A surprising stat, historical market parallel, or sharp quote that makes the reader say "huh." 2-3 sentences. Reward for reading to the end.]

---
*[DATE] · ~[X] min read · Not financial advice*

---

Return the newsletter as a JSON object with a single "markdown" key containing the complete newsletter text.
Example: {"markdown": "**Daily Finance Brief** | Monday, January 15, 2025\\n\\n..."}"""


def run(orchestrator_output: dict) -> dict:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    date_str = orchestrator_output.get("date", datetime.utcnow().strftime("%Y-%m-%d"))
    user_prompt = (
        f"Write today's Daily Finance Brief newsletter for {date_str}.\n\n"
        f"Orchestrator plan and raw data:\n{json.dumps(orchestrator_output, indent=2)}"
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
            f"Writer returned invalid/truncated JSON (stop_reason={response.stop_reason}, "
            f"output_tokens={response.usage.output_tokens}): {e}"
        ) from e
    result["date"] = date_str
    result["agent"] = "writer"

    output_path = DATA_OUTPUTS_DIR / "writer.json"
    output_path.write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    import sys
    orc_path = DATA_OUTPUTS_DIR / "orchestrator.json"
    if not orc_path.exists():
        print("Run orchestrator.py first.")
        sys.exit(1)
    orc_data = json.loads(orc_path.read_text())
    result = run(orc_data)
    print(result["markdown"])
