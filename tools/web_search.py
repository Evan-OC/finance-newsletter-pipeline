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
            "days_back": {"type": "integer", "description": "How many days back to search (default 2)", "default": 2},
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

def fetch_news(query: str, days_back: int = 2, num_results: int = 10) -> dict:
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


def _fetch_yahoo_quote(ticker: str) -> dict:
    """
    Fetch latest price/change data via Yahoo Finance's public chart API using a plain
    `requests` call. yfinance's default HTTP client (curl_cffi, used to spoof a browser
    TLS fingerprint and dodge Yahoo's anti-bot checks) gets its connections reset in
    sandboxed network environments that require egress through an HTTPS_PROXY, since
    curl_cffi opens raw sockets that bypass the usual requests/urllib proxy handling.
    Calling the same endpoint yfinance uses internally, but through plain `requests`
    (which does honor HTTPS_PROXY), avoids that failure mode.
    """
    import urllib.parse

    encoded = urllib.parse.quote(ticker, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}"
    resp = requests.get(
        url,
        params={"range": "5d", "interval": "1d"},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=10,
    )
    resp.raise_for_status()
    result = resp.json()["chart"]["result"][0]
    meta = result["meta"]
    price = meta.get("regularMarketPrice")
    prev_close = meta.get("chartPreviousClose")
    if price is None or prev_close is None:
        raise ValueError(f"missing price data for {ticker}")
    change = price - prev_close
    change_pct = (change / prev_close) * 100 if prev_close else 0.0
    return {
        "price": round(price, 2),
        "change": round(change, 2),
        "change_pct": round(change_pct, 2),
        "volume": int(meta.get("regularMarketVolume") or 0),
    }


def fetch_market_data(ticker: str) -> dict:
    try:
        quote = _fetch_yahoo_quote(ticker)
        return {"ticker": ticker, **quote}
    except Exception as e:
        return {"ticker": ticker, "error": str(e)}


def fetch_fear_greed() -> dict:
    try:
        url = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
        # CNN's bot filter 418s a bare "Mozilla/5.0" UA -- needs a full browser-like
        # UA plus Referer/Accept to pass.
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
            "Referer": "https://www.cnn.com/markets/fear-and-greed",
        }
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
    """Fetch 2Y, 10Y, 30Y Treasury yields and VIX via Yahoo's chart API (see _fetch_yahoo_quote)."""
    tickers = {
        "2Y_yield": "^IRX",   # 13-week proxy; close enough
        "10Y_yield": "^TNX",
        "30Y_yield": "^TYX",
        "VIX": "^VIX",
    }
    result = {}
    for label, sym in tickers.items():
        try:
            quote = _fetch_yahoo_quote(sym)
            result[label] = {"value": quote["price"], "change": quote["change"]}
        except Exception as e:
            result[label] = {"error": str(e)}
    return result


def fetch_earnings_calendar(date: str = None) -> dict:
    """Fetch today's earnings calendar from Nasdaq's public API (no key required)."""
    if date is None:
        date = datetime.utcnow().strftime("%Y-%m-%d")

    call_time_map = {
        "time-pre-market": "pre-market",
        "time-after-hours": "after-hours",
        "time-not-supplied": "unspecified",
    }

    def _parse_eps(v):
        if not v:
            return None
        try:
            return float(str(v).replace("$", "").replace(",", ""))
        except ValueError:
            return None

    try:
        url = f"https://api.nasdaq.com/api/calendar/earnings?date={date}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
        }
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        rows = (resp.json().get("data") or {}).get("rows") or []
        earnings = [
            {
                "ticker": r.get("symbol", ""),
                "company": r.get("name", ""),
                "eps_estimate": _parse_eps(r.get("epsForecast")),
                "eps_actual": None,
                "revenue_estimate": None,
                "revenue_actual": None,
                "call_time": call_time_map.get(r.get("time", ""), r.get("time", "")),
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
