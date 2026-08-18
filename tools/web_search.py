"""Shared tool definitions and implementations used by all agents."""

import json
import requests
from datetime import datetime, timedelta
from config import NEWSAPI_KEY, POLYGON_API_KEY


# ── Anthropic tool schemas ────────────────────────────────────────────────────

TOOL_FETCH_NEWS = {
    "name": "fetch_news",
    "description": "Fetch recent financial news headlines from NewsAPI",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query (e.g. 'S&P 500', 'earnings', 'Fed')"},
            "days_back": {"type": "integer", "description": "How many days back to search (default 1)", "default": 1},
            "num_results": {"type": "integer", "description": "Max articles to return (default 10)", "default": 10},
        },
        "required": ["query"],
    },
}

TOOL_FETCH_MARKET_DATA = {
    "name": "fetch_market_data",
    "description": "Fetch current price, change, and volume for a stock or ETF ticker",
    "input_schema": {
        "type": "object",
        "properties": {
            "ticker": {"type": "string", "description": "Ticker symbol (e.g. 'SPY', 'AAPL')"},
        },
        "required": ["ticker"],
    },
}

TOOL_FETCH_FEAR_GREED = {
    "name": "fetch_fear_greed",
    "description": "Fetch the CNN Fear & Greed Index current value and label",
    "input_schema": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}

TOOL_FETCH_EARNINGS_CALENDAR = {
    "name": "fetch_earnings_calendar",
    "description": "Fetch today's earnings calendar from Yahoo Finance",
    "input_schema": {
        "type": "object",
        "properties": {
            "date": {"type": "string", "description": "Date in YYYY-MM-DD format (default: today)"},
        },
        "required": [],
    },
}

TOOL_FETCH_BOND_YIELDS = {
    "name": "fetch_bond_yields",
    "description": "Fetch current US Treasury bond yields and the VIX volatility index",
    "input_schema": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}

ALL_TOOLS = [TOOL_FETCH_NEWS, TOOL_FETCH_MARKET_DATA, TOOL_FETCH_FEAR_GREED, TOOL_FETCH_EARNINGS_CALENDAR, TOOL_FETCH_BOND_YIELDS]


# ── Implementations ───────────────────────────────────────────────────────────

def fetch_news(query: str, days_back: int = 1, num_results: int = 10) -> dict:
    if not NEWSAPI_KEY:
        return {"error": "NEWSAPI_KEY not set", "articles": []}

    from_date = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%dT%H:%M:%SZ")
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "from": from_date,
        "sortBy": "relevancy",
        "pageSize": num_results,
        "language": "en",
        "apiKey": NEWSAPI_KEY,
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    articles = [
        {
            "headline": a.get("title", ""),
            "source": a.get("source", {}).get("name", ""),
            "url": a.get("url", ""),
            "published_at": a.get("publishedAt", ""),
            "summary": a.get("description", ""),
        }
        for a in data.get("articles", [])
    ]
    return {"query": query, "articles": articles}


def fetch_market_data(ticker: str) -> dict:
    try:
        import yfinance as yf
        t = yf.Ticker(ticker)
        info = t.fast_info
        hist = t.history(period="2d")
        if len(hist) < 2:
            return {"ticker": ticker, "error": "insufficient history"}
        prev_close = float(hist["Close"].iloc[-2])
        current = float(hist["Close"].iloc[-1])
        change = current - prev_close
        change_pct = (change / prev_close) * 100
        return {
            "ticker": ticker,
            "price": round(current, 2),
            "change": round(change, 2),
            "change_pct": round(change_pct, 2),
            "volume": int(hist["Volume"].iloc[-1]),
        }
    except Exception as e:
        return {"ticker": ticker, "error": str(e)}


def fetch_fear_greed() -> dict:
    try:
        url = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        score = data.get("fear_and_greed", {})
        return {
            "value": round(float(score.get("score", 0)), 1),
            "label": score.get("rating", "Unknown"),
            "previous_close": round(float(score.get("previous_close", 0)), 1),
            "one_week_ago": round(float(score.get("one_week_ago", 0)), 1),
        }
    except Exception as e:
        return {"error": str(e)}


def fetch_bond_yields() -> dict:
    """Fetch 2Y, 10Y, 30Y Treasury yields and VIX via yfinance."""
    tickers = {
        "2Y_yield": "^IRX",   # 13-week proxy; close enough
        "10Y_yield": "^TNX",
        "30Y_yield": "^TYX",
        "VIX": "^VIX",
    }
    result = {}
    try:
        import yfinance as yf
        for label, sym in tickers.items():
            try:
                t = yf.Ticker(sym)
                hist = t.history(period="2d")
                if len(hist) >= 1:
                    val = round(float(hist["Close"].iloc[-1]), 2)
                    prev = round(float(hist["Close"].iloc[-2]), 2) if len(hist) >= 2 else val
                    result[label] = {"value": val, "change": round(val - prev, 2)}
            except Exception as e:
                result[label] = {"error": str(e)}
    except Exception as e:
        return {"error": str(e)}
    return result


def fetch_earnings_calendar(date: str = None) -> dict:
    if date is None:
        date = datetime.utcnow().strftime("%Y-%m-%d")
    try:
        import yfinance as yf
        cal = yf.utils.get_json(f"https://finance.yahoo.com/calendar/earnings?day={date}")
        rows = cal.get("context", {}).get("dispatcher", {}).get("stores", {}).get("ScreenerResultsStore", {}).get("results", {}).get("rows", [])
        earnings = [
            {
                "ticker": r.get("ticker", ""),
                "company": r.get("companyshortname", ""),
                "eps_estimate": r.get("epsestimate"),
                "eps_actual": r.get("epsactual"),
                "revenue_estimate": r.get("revenueestimate"),
                "revenue_actual": r.get("revenueactual"),
                "call_time": r.get("startdatetimetype", ""),
            }
            for r in rows
        ]
        return {"date": date, "earnings": earnings}
    except Exception as e:
        return {"date": date, "error": str(e), "earnings": []}


# ── Tool router ───────────────────────────────────────────────────────────────

def execute_tool(tool_name: str, tool_input: dict) -> str:
    dispatch = {
        "fetch_news": lambda i: fetch_news(**i),
        "fetch_market_data": lambda i: fetch_market_data(**i),
        "fetch_fear_greed": lambda i: fetch_fear_greed(),
        "fetch_earnings_calendar": lambda i: fetch_earnings_calendar(**i),
        "fetch_bond_yields": lambda i: fetch_bond_yields(),
    }
    fn = dispatch.get(tool_name)
    if fn is None:
        return json.dumps({"error": f"Unknown tool: {tool_name}"})
    try:
        result = fn(tool_input)
        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": str(e)})
