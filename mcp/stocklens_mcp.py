import datetime as dt
import json
import logging
import os
from urllib.parse import quote

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

API = os.environ.get("STOCKLENS_API", "http://127.0.0.1:8000/api").rstrip("/")
MAX_LIST = 40
HOLDING_FIELDS = ("symbol", "name", "kind", "broker", "quantity", "invested", "value", "pnl_pct", "day_change_pct", "xirr", "weight_pct", "sector")
READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)

logging.getLogger("httpx").setLevel(logging.WARNING)
mcp = FastMCP("stocklens")


def compact(obj, max_list=MAX_LIST):
    if isinstance(obj, float):
        return round(obj, 2)
    if isinstance(obj, dict):
        return {k: compact(v, max_list) for k, v in obj.items() if v is not None and v != [] and v != {}}
    if isinstance(obj, list):
        items = [compact(v, max_list) for v in obj[:max_list]]
        if len(obj) > max_list:
            items.append(f"... {len(obj) - max_list} more")
        return items
    return obj


def downsample(rows, n):
    if len(rows) <= n:
        return rows
    step = (len(rows) - 1) / (n - 1)
    return [rows[round(i * step)] for i in range(n)]


def get(path, **params):
    params = {k: v for k, v in params.items() if v is not None}
    r = httpx.get(f"{API}{path}", params=params, timeout=30)
    if r.status_code == 404:
        return {"error": "not found", "path": path}
    r.raise_for_status()
    return r.json()


def out(data, max_list=MAX_LIST):
    return json.dumps(compact(data, max_list), separators=(",", ":"), default=str)


@mcp.tool(annotations=READ, description='Totals, day change, XIRR and every holding. scope: all, stocks or mf. Amounts in INR.')
def portfolio_summary(scope: str = "all") -> str:
    data = get("/portfolio", scope=scope)
    data["holdings"] = [{k: h.get(k) for k in HOLDING_FIELDS} for h in data.get("holdings", [])]
    return out(data, max_list=80)


@mcp.tool(annotations=READ, description="One stock or ETF by NSE symbol: price, fundamentals and the user's dated buys and sells.")
def holding_detail(symbol: str) -> str:
    symbol = quote(symbol.upper(), safe="&")
    return out({
        "stock": get(f"/stocks/{symbol}"),
        "fundamentals": get(f"/stocks/{symbol}/fundamentals"),
        "transactions": get("/stock-transactions", symbol=symbol),
    })


@mcp.tool(annotations=READ, description="One mutual fund by AMFI scheme code: details, the user's position and the last 30 NAVs.")
def fund_detail(code: int) -> str:
    data = get(f"/mf/{code}")
    if isinstance(data.get("navs"), list):
        data["navs"] = data["navs"][-30:]
    return out(data)


@mcp.tool(annotations=READ, description='Daily closes for a stock, ETF or index symbol over the last `days` days, at most 60 points.')
def price_history(symbol: str, days: int = 365) -> str:
    start = dt.date.today() - dt.timedelta(days=max(days, 1))
    data = get(f"/prices/{quote(symbol.upper(), safe='&')}", **{"from": start.isoformat()})
    rows = data if isinstance(data, list) else data.get("prices", data)
    if isinstance(rows, list):
        rows = downsample(rows, 60)
        return out(rows, max_list=60)
    return out(data)


@mcp.tool(annotations=READ, description='Look-through split by asset class, sector, market cap and top companies, including what funds hold.')
def exposure(scope: str = "all") -> str:
    return out(get("/portfolio/exposure", scope=scope), max_list=20)


@mcp.tool(annotations=READ, description="Month-to-date biggest movers net of money added, and the drop from the portfolio's peak.")
def movers() -> str:
    return out(get("/portfolio/insights"))


@mcp.tool(annotations=READ, description='Portfolio XIRR next to the XIRR the same dated money would have earned in each index.')
def benchmarks() -> str:
    return out(get("/portfolio/benchmarks"))


@mcp.tool(annotations=READ, description='Realised and unrealised gains split short and long term for the current Indian financial year.')
def tax_summary() -> str:
    return out(get("/tax"))


@mcp.tool(annotations=READ, description='Monthly SIPs: fund, broker, amount, day of month, start and end, instalments entered.')
def sips() -> str:
    return out(get("/sips"))


@mcp.tool(annotations=READ, description='Find NSE/BSE listed securities by name, symbol or ISIN.')
def search_security(q: str) -> str:
    return out(get("/securities/search", q=q, limit=10))


@mcp.tool(annotations=READ, description="When prices were last updated, whether live prices are running and whether today's ICICI login is valid.")
def market_status() -> str:
    return out(get("/status"))


if __name__ == "__main__":
    port = os.environ.get("MCP_HTTP_PORT")
    if port:
        mcp.settings.port = int(port)
        mcp.settings.stateless_http = True
        mcp.run(transport="streamable-http")
    else:
        mcp.run()
