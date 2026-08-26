# Workflow: Daily Finance Newsletter Pipeline

**Objective**: Generate and deliver a daily finance newsletter by 7 AM ET on weekdays.

## Inputs Required
- All API keys present in `.env` (see `.env.example`)
- `NEWSLETTER_TO_EMAIL` set in `.env`

## Execution

### Manual run (test / dry run)
```bash
python main.py --dry-run
```
Runs the full pipeline but skips email delivery. Final newsletter saved to `data/outputs/newsletter_final.md`.

### Manual run with delivery
```bash
python main.py
```

### Scheduled daily delivery
```bash
python scheduler.py
```
Runs continuously, triggering at 07:00 ET on weekdays.

## Pipeline Steps

| Step | Agent | Input | Output |
|------|-------|-------|--------|
| 1a | `news_aggregator` | NewsAPI | `data/outputs/news_aggregator.json` |
| 1b | `market_watcher` | yfinance + Polygon | `data/outputs/market_watcher.json` |
| 1c | `earnings_analyst` | Yahoo Finance + NewsAPI | `data/outputs/earnings_analyst.json` |
| 1d | `sentiment_tracker` | CNN F&G + NewsAPI | `data/outputs/sentiment_tracker.json` |
| 2 | `orchestrator` | All 4 JSONs | `data/outputs/orchestrator.json` |
| 3 | `writer` | Orchestrator JSON | `data/outputs/writer.json` |
| 4 | `editor` | Writer JSON + raw inputs | `data/outputs/newsletter_final.md` |
| 5 | Delivery | Final markdown | Email via SendGrid |

Steps 1a-1d run **in parallel**.

## Testing Individual Agents
```bash
python agents/news_aggregator.py
python agents/market_watcher.py
python agents/earnings_analyst.py
python agents/sentiment_tracker.py
```

## Running Tests
```bash
pytest tests/
```

## Newsletter Design Standards

Based on research into the top finance newsletters by subscriber count (2025-2026):

| Newsletter | Subs | Key Format Element |
|---|---|---|
| Morning Brew | 4M+ | Emoji sections, market snapshot at top, "Tour de Headlines" quick hits, "Brew's Bets" forward-looker |
| The Daily Upside | 1M+ | "Good morning" hook, 3 deep dives with "Why it matters", "Extra Upside" reward section |
| Axios Markets | Daily | Smart Brevity: "Why it matters", "Yes, but", "The bottom line", "Go deeper" labels |
| Bloomberg Markets Daily | Terminal | Numbered items, precision numbers, "Here's what's moving markets" framing |
| Finimize | 1M+ | 8 hrs research per piece, expert analyst voice, investment-angle framing |

**Elements incorporated into this pipeline:**
- ☕ Punchy opener hook (Morning Brew)
- Today's teasers · bullet · separated (Axios)
- Market Snapshot table with yields + VIX (Bloomberg)
- "Why it matters" / "Yes, but" / "The bottom line" per story (Axios Smart Brevity)
- ⚡ Quick Hits section (Morning Brew Tour de Headlines)
- 📅 On the Radar economic calendar (Bloomberg)
- 🔍 One Thing to Watch with 3-5 year structural context (The Daily Upside)
- 🎯 Just One More Thing reward section (Morning Brew Brew's Bets + Daily Upside Extra Upside)
- Target 800-1,100 words, ~5 min read (all top newsletters)

## Edge Cases

**Market closed (weekend/holiday)**: The scheduler skips weekends. For US holidays, add dates to
an exclusion list in `scheduler.py`. yfinance returns no data for closed days — market_watcher
will include an error field; orchestrator handles gracefully.

**API rate limits**:
- NewsAPI free tier: 100 requests/day. With 3 agents × 2-3 queries each = ~9 requests/run. Fine.
- yfinance: no hard rate limit but avoid rapid repeat calls. The 10 ticker fetches per run is fine.
- Anthropic: orchestrator/writer/editor use up to 8192 output tokens (raised from 4096 — see below).

**JSON parse failures**: If an agent returns malformed JSON, `run_agent()` in `base.py` will raise
`json.JSONDecodeError`. The orchestrator's `_run_specialists()` catches per-agent exceptions and
includes `{"error": "..."}` in the payload. The orchestrator/writer/editor will note missing data.

**SendGrid bounce**: Check `data/outputs/editor.json` for the last run's output. Re-send manually:
```bash
python -c "
from main import send_email, markdown_to_html
from pathlib import Path
md = Path('data/outputs/newsletter_final.md').read_text()
send_email('Daily Finance Brief — resend', markdown_to_html(md))
"
```

## Known Quirks / Learnings

- CNN Fear & Greed endpoint: `https://production.dataviz.cnn.io/index/fearandgreed/graphdata`
  Returns JSON directly; requires a browser-like User-Agent header.
- Yahoo Finance earnings calendar via `yf.utils.get_json` is unofficial and may break on yfinance
  updates. If it fails, earnings_analyst falls back to news-only mode.
- The `schedule` library uses local system time; if running on a server set `TZ=America/New_York`.
- **max_tokens truncation (found 2026-08-26)**: `orchestrator.py`, `writer.py`, and `editor.py` each
  called the API with `max_tokens=4096`. Their JSON outputs (structured plan / full ~1000-word
  newsletter wrapped in JSON / fact-checked newsletter + metadata) can exceed that, so the model's
  response gets cut off mid-string and `json.loads()` raises `JSONDecodeError: Unterminated string`.
  Fixed by raising `max_tokens` to 8192 in all three agents; also wrapped the `json.loads()` calls
  so a future truncation raises a clear error including `stop_reason` and `output_tokens` instead of
  a bare `JSONDecodeError`. If this recurs even at 8192, consider streaming or splitting the
  newsletter body out of the JSON envelope (e.g. editor returns markdown as a separate field/file
  rather than escaped inside JSON).
