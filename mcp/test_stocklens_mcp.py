import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

FIXTURES = {
    "/api/portfolio": {"total_value": 123456.789, "xirr": 0.1234, "holdings": [{"symbol": "ITC", "value": 1000.0, "note": None}]},
    "/api/stocks/ITC": {"symbol": "ITC", "close": 400.123},
    "/api/stocks/ITC/fundamentals": {"pe": 25.5},
    "/api/stock-transactions": [{"symbol": "ITC", "quantity": 10}],
    "/api/mf/120503": {"name": "Fund", "navs": [{"date": f"d{i}", "nav": i + 0.5} for i in range(100)]},
    "/api/prices/ITC": [{"date": f"d{i}", "close": float(i)} for i in range(300)],
    "/api/portfolio/exposure": {"companies": [{"name": f"c{i}"} for i in range(50)]},
    "/api/portfolio/insights": {"movers": {"up": [], "down": []}},
    "/api/portfolio/benchmarks": {"indices": []},
    "/api/tax": {"fy": "2026-27"},
    "/api/sips": [{"amount": 5000}],
    "/api/securities/search": [{"symbol": "ITC"}],
    "/api/status": {"live_at": None},
}
SEEN = []


class Stub(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        SEEN.append((u.path, parse_qs(u.query)))
        body = FIXTURES.get(u.path)
        self.send_response(200 if body is not None else 404)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body if body is not None else {"detail": "nf"}).encode())

    def log_message(self, *a):
        pass


def main():
    srv = HTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.environ["STOCKLENS_API"] = f"http://127.0.0.1:{srv.server_port}/api"
    import stocklens_mcp as m

    p = json.loads(m.portfolio_summary("stocks"))
    assert p["total_value"] == 123456.79 and "note" not in p["holdings"][0]
    assert SEEN[-1] == ("/api/portfolio", {"scope": ["stocks"]})

    h = json.loads(m.holding_detail("itc"))
    assert h["stock"]["close"] == 400.12 and h["transactions"][0]["quantity"] == 10
    assert SEEN[-1] == ("/api/stock-transactions", {"symbol": ["ITC"]})

    f = json.loads(m.fund_detail(120503))
    assert len(f["navs"]) == 30 and f["navs"][-1]["nav"] == 99.5

    ph = json.loads(m.price_history("itc", 30))
    assert len(ph) == 60 and ph[0]["close"] == 0 and ph[-1]["close"] == 299
    assert "from" in SEEN[-1][1]

    e = json.loads(m.exposure())
    assert len(e["companies"]) == 21 and e["companies"][-1] == "... 30 more"

    for fn in (m.movers, m.benchmarks, m.tax_summary, m.sips, m.market_status):
        json.loads(fn())
    assert json.loads(m.search_security("itc"))[0]["symbol"] == "ITC"

    assert json.loads(m.fund_detail(1))["error"] == "not found"

    assert m.downsample(list(range(5)), 60) == list(range(5))
    srv.shutdown()
    print("ok")


if __name__ == "__main__":
    main()
