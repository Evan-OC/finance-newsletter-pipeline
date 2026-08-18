# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

# Agent Instructions

You're working inside the **WAT framework** (Workflows, Agents, Tools). This architecture separates concerns so that probabilistic AI handles reasoning while deterministic code handles execution. That separation is what makes this system reliable.

## The WAT Architecture

**Layer 1: Workflows (The Instructions)**
- Markdown SOPs stored in `workflows/`
- Each workflow defines the objective, required inputs, which tools to use, expected outputs, and how to handle edge cases
- Written in plain language, the same way you'd brief someone on your team

**Layer 2: Agents (The Decision-Maker)**
- This is your role. You're responsible for intelligent coordination.
- Read the relevant workflow, run tools in the correct sequence, handle failures gracefully, and ask clarifying questions when needed
- Example: If you need to pull data from a website, read `workflows/scrape_website.md`, figure out the required inputs, then execute `tools/scrape_single_site.py`

**Layer 3: Tools (The Execution)**
- Python scripts in `tools/` that do the actual work
- API calls, data transformations, file operations, database queries
- Credentials and API keys are stored in `.env`

**Why this matters:** When AI tries to handle every step directly, accuracy drops fast. If each step is 90% accurate, you're down to 59% success after just five steps. By offloading execution to deterministic scripts, you stay focused on orchestration and decision-making where you excel.

## How to Operate

**1. Look for existing tools first**
Before building anything new, check `tools/` based on what your workflow requires. Only create new scripts when nothing exists for that task.

**2. Learn and adapt when things fail**
When you hit an error:
- Read the full error message and trace
- Fix the script and retest (if it uses paid API calls or credits, check before running again)
- Document what you learned in the workflow (rate limits, timing quirks, unexpected behavior)

**3. Keep workflows current**
Workflows should evolve as you learn. Don't create or overwrite workflows without asking unless explicitly told to — these are preserved instructions, not disposable artifacts.

## The Self-Improvement Loop

Every failure is a chance to make the system stronger:
1. Identify what broke → fix the tool → verify the fix → update the workflow → move on

---

## Project: Daily Finance Newsletter Pipeline

This project builds a fully automated multi-agent AI pipeline that produces a daily finance newsletter. See `finance_newsletter_brief.md` for the full spec.

### Pipeline Flow

1. **4 specialist agents run in parallel**: market watcher, news aggregator, earnings analyst, sentiment tracker
2. **Orchestrator agent**: merges outputs, scores by importance, decides newsletter structure
3. **Writer agent**: drafts newsletter prose in consistent editorial voice
4. **Editor/QA agent**: fact-checks numbers against raw agent JSON, removes hallucinations, enforces style
5. **Delivery**: email via SendGrid or Beehiiv/Substack API on a daily schedule

### Project Structure

```
agents/
    market_watcher.py       # Yahoo Finance, Polygon.io → JSON
    news_aggregator.py      # NewsAPI, Benzinga → JSON
    earnings_analyst.py     # SEC EDGAR, earnings calendar → JSON
    sentiment_tracker.py    # Reddit API, CNN Fear & Greed → JSON
    orchestrator.py         # merges all 4 agent outputs
    writer.py               # drafts newsletter markdown
    editor.py               # QA and fact-check pass
data/
    outputs/                # each agent dumps structured JSON here
tools/
    web_search.py           # shared reusable tool definitions
tests/
    test_*.py               # one test per agent verifying structured JSON output
main.py                     # runs full pipeline end to end
scheduler.py                # daily cron trigger
config.py                   # API keys and settings constants
.env                        # secrets (never commit)
credentials.json, token.json  # Google OAuth (gitignored)
.tmp/                       # temporary/intermediate files, regenerated as needed
workflows/                  # markdown SOPs
```

### Tech Stack

- **Language**: Python
- **AI**: Anthropic SDK (`anthropic`), model `claude-opus-4-5`
- **Scheduling**: `schedule` library or cron / GitHub Actions
- **Delivery**: SendGrid, Beehiiv, or Substack API

### Core Agent Pattern

Every agent follows this structure:

```python
import anthropic
from config import ANTHROPIC_API_KEY

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

def run_agent(agent_name: str, system_prompt: str, user_prompt: str, tools: list) -> dict:
    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=2048,
        system=system_prompt,
        tools=tools,
        messages=[{"role": "user", "content": user_prompt}]
    )
    return parse_agent_output(response)
```

### Build Order

1. `config.py` — API keys, settings, constants
2. `tools/web_search.py` — shared tool definitions used by all agents
3. `agents/news_aggregator.py` — start here, easiest to test
4. `agents/market_watcher.py`
5. `agents/earnings_analyst.py`
6. `agents/sentiment_tracker.py`
7. `agents/orchestrator.py` — wires together the 4 specialist agents
8. `agents/writer.py`
9. `agents/editor.py`
10. `main.py` — full pipeline runner
11. `scheduler.py` — daily automation
12. `tests/` — one test per agent verifying structured JSON output

### Key Constraints

- Each agent's JSON output becomes the next agent's input — keep schemas consistent across the pipeline
- The editor/QA agent must cross-reference numbers against the raw agent JSON, not the writer's prose
- Start with manual runs via `main.py` before adding the scheduler
- Each agent JSON output is saved to `data/outputs/` before passing downstream

### Newsletter Output Format

Modeled after Morning Brew (4M subs), Axios Markets, and The Daily Upside (1M subs).
Target: 800-1,100 words, under 5-minute read.

```markdown
☕ **Daily Finance Brief** | [WEEKDAY, MONTH DD, YYYY]

[OPENING HOOK — 1-2 punchy sentences. Tease the day's biggest story.]

**Today:** [teaser 1] · [teaser 2] · [teaser 3]

---

## 📊 Market Snapshot
[Table: SPY/QQQ/DIA/IWM with price + % change]
Rates & Volatility: 10Y yield, VIX
Best/worst sector line
[1-2 sentence market theme]

## 🗞️ Top Stories
[3-5 stories, each with:]
  ### [HEADLINE]
  [3-5 sentence analysis]
  **Why it matters:** [1-2 sentences]
  **Yes, but:** [counterpoint]
  **The bottom line:** [1 sentence]

## ⚡ Quick Hits
[3-5 one-liner bullets with ticker/topic + specific numbers]

## 💼 Earnings Watch
[Named companies, actual vs. estimate, stock reaction]

## 🌡️ Sentiment Pulse
[F&G value + label + trend + practical investor take]

## 📅 On the Radar
[Today's data releases + this week's key catalysts]

## 🔍 One Thing to Watch
[Structural 3-5 year context. Specific trigger to watch.]

## 🎯 Just One More Thing
[Surprising stat, historical parallel, or quote. Reward for reading to the end.]

---
*[DATE] · ~X min read · Not financial advice*
```

### API Keys Required

| Service | Purpose |
|---|---|
| Anthropic | All AI agents |
| Polygon.io | Market data |
| NewsAPI | Headlines |
| Reddit API | Sentiment |
| SendGrid | Email delivery |

---

## File Structure Rules

- **Deliverables**: Final outputs go to cloud services (Google Sheets, email, Substack) — not local files
- **Intermediates**: Everything in `.tmp/` is disposable and regenerated as needed
- **Secrets**: `.env` only — never hardcode keys anywhere else
