"""Market Watcher Agent — pulls price data for major indices and notable movers."""

import json
from datetime import datetime
from agents.base import run_agent
from tools.web_search import TOOL_FETCH_MARKET_DATA, TOOL_FETCH_BOND_YIELDS
from config import DATA_OUTPUTS_DIR

SYSTEM_PROMPT = """You are a market data analyst agent. Fetch current price and performance data
for the major US market indices, sectors, commodities, and rates.

Step 1 — Call fetch_bond_yields once to get Treasury yields and VIX.

Step 2 — Call fetch_market_data for each ticker in order:
  Indices: SPY, QQQ, DIA, IWM
  Sectors: XLK, XLF, XLE, XLV, XLI, XLC, XLY, XLP, XLU, XLRE, XLB
  Commodities/Alts: GLD, SLV, USO, BTC-USD
  Fixed income: TLT, HYG

After fetching all data, identify:
- Best and worst performing index
- Top 3 and bottom 3 sectors
- Notable market themes
- Whether the VIX signals elevated fear or complacency

Return ONLY valid JSON matching this exact schema — no prose, no markdown:
{
  "agent": "market_watcher",
  "timestamp": "<ISO 8601>",
  "rates_and_volatility": {
    "vix": {"value": 0.0, "change": 0.0, "signal": "<calm|elevated|fear>"},
    "yield_10y": {"value": 0.0, "change": 0.0},
    "yield_2y": {"value": 0.0, "change": 0.0},
    "yield_30y": {"value": 0.0, "change": 0.0},
    "yield_curve_spread": 0.0
  },
  "indices": {
    "SPY": {"price": 0.0, "change": 0.0, "change_pct": 0.0, "volume": 0},
    "QQQ": {"price": 0.0, "change": 0.0, "change_pct": 0.0, "volume": 0},
    "DIA": {"price": 0.0, "change": 0.0, "change_pct": 0.0, "volume": 0},
    "IWM": {"price": 0.0, "change": 0.0, "change_pct": 0.0, "volume": 0}
  },
  "sectors": {
    "XLK": {"price": 0.0, "change_pct": 0.0, "name": "Technology"},
    "XLF": {"price": 0.0, "change_pct": 0.0, "name": "Financials"},
    "XLE": {"price": 0.0, "change_pct": 0.0, "name": "Energy"},
    "XLV": {"price": 0.0, "change_pct": 0.0, "name": "Healthcare"},
    "XLI": {"price": 0.0, "change_pct": 0.0, "name": "Industrials"},
    "XLC": {"price": 0.0, "change_pct": 0.0, "name": "Communication"},
    "XLY": {"price": 0.0, "change_pct": 0.0, "name": "Consumer Discretionary"},
    "XLP": {"price": 0.0, "change_pct": 0.0, "name": "Consumer Staples"},
    "XLU": {"price": 0.0, "change_pct": 0.0, "name": "Utilities"},
    "XLRE": {"price": 0.0, "change_pct": 0.0, "name": "Real Estate"},
    "XLB": {"price": 0.0, "change_pct": 0.0, "name": "Materials"}
  },
  "commodities": {
    "GLD": {"price": 0.0, "change_pct": 0.0, "name": "Gold"},
    "SLV": {"price": 0.0, "change_pct": 0.0, "name": "Silver"},
    "USO": {"price": 0.0, "change_pct": 0.0, "name": "Oil"},
    "BTC-USD": {"price": 0.0, "change_pct": 0.0, "name": "Bitcoin"}
  },
  "fixed_income": {
    "TLT": {"price": 0.0, "change_pct": 0.0, "name": "Long Bonds"},
    "HYG": {"price": 0.0, "change_pct": 0.0, "name": "High Yield"}
  },
  "summary": {
    "best_index": "<ticker>",
    "worst_index": "<ticker>",
    "top_sectors": ["<ticker>", "<ticker>", "<ticker>"],
    "bottom_sectors": ["<ticker>", "<ticker>", "<ticker>"],
    "risk_tone": "<risk-on|risk-off|mixed>",
    "market_theme": "<1-2 sentence characterization of today's market>"
  }
}"""

USER_PROMPT = f"Fetch market data for all major indices, sectors, and asset classes. Today is {datetime.utcnow().strftime('%Y-%m-%d')}."

TOOLS = [TOOL_FETCH_MARKET_DATA, TOOL_FETCH_BOND_YIELDS]


def run() -> dict:
    result = run_agent("market_watcher", SYSTEM_PROMPT, USER_PROMPT, TOOLS)
    output_path = DATA_OUTPUTS_DIR / "market_watcher.json"
    output_path.write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    import pprint
    pprint.pprint(run())
