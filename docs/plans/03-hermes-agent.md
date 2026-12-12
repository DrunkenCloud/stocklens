# Plan 3: Hermes agent for StockLens

**Status (12 Dec 2026):** phase 1a is built (`mcp/`, see `mcp/CLAUDE.md`). The user is practising with Hermes on the
laptop: local backend on a restored backup, OpenRouter free model, Discord DMs instead of Telegram (bot private,
owner-only allowlist, Discord tools limited to `stocklens, web, memory, clarify, todo, session_search`). The rest is on
hold until the user says go; the VM move waits for the Oracle server (plan 2).

Originally **on hold**: build only when the user says go. Decisions D3, D4, D6 in `README.md` are final: approval on
Telegram *and* on the website, ₹20,000/day cap, and Hermes never trades on its own.

Do plan 2 (VM resize) first. Read [hermes-knowledge.md](hermes-knowledge.md) before starting.

## What the user wants

- Talk to an agent (Telegram) about their portfolio and the market.
- It watches the market and their holdings and sends updates on its own: a holding falling sharply, news or filings
  about something they hold.
- It can prepare trades. Trades run only after the user checks and approves each one.

## Architecture

```
Telegram ──► Hermes gateway (user service on the VM, hosted LLM over HTTPS)
                │  stdio
                ▼
        stocklens-mcp  (new, mcp/ in this repo; tools = thin wrappers over HTTP)
                │  HTTP 127.0.0.1:8000
                ▼
        StockLens backend (FastAPI)  ──► Postgres
                │
                ├── POST /api/orders/{id}/confirm   ◄── step 1: user confirms on Telegram (code typed back, see phase 3)
                └── POST /api/orders/{id}/approve   ◄── step 2: user clicks Approve in the web page (behind Caddy password)
                        └── Breeze place_order (ICICI only), only if ORDERS_ENABLED=1, confirmed, and under ₹20,000/day
```

Why this shape:

- **The agent never holds credentials.** The MCP server talks only to `http://127.0.0.1:8000/api`, the way
  `pipeline/jobs/daily_report.py` does. It never imports backend or pipeline code and never reads `.env`.
- **The agent cannot place orders.** Its only order tool creates a *proposal* row. Execution needs a separate HTTP
  call that only the web page makes, after the user clicks Approve, behind the site-wide Caddy password. Trading
  brokers that let assistants handle orders follow the same split (see knowledge file: Webull, Pluang, TradeGuard).
- **No shell for the agent.** Hermes ships terminal and code-execution tools. On this VM they could read `.env`
  (Breeze keys, DB password). Disable them (phase 1, step 4).
- **Alerts don't burn tokens.** Watchers are Hermes *no-agent* cron scripts. They print nothing on a quiet tick, and the
  agent wakes only when there is something to say.

## Phase 1: read-only agent you can chat with

### 1a. MCP server (`mcp/`)

- New directory `mcp/` with its own venv and `requirements.txt` (`mcp` (official Python SDK), `httpx`). Python 3.10 on
  the VM: no 3.11+ syntax (root `CLAUDE.md`).
- `mcp/stocklens_mcp.py`: a stdio MCP server (`FastMCP`) whose tools call the backend. Base URL from env
  `STOCKLENS_API` (default `http://127.0.0.1:8000/api`). Send header `X-StockLens: 1` on every POST/PUT/DELETE
  (CSRF guard, see `backend/CLAUDE.md`). Return compact JSON (trim fields, round numbers): the model
  pays for every token.
- Tools (all read-only, mark `readOnlyHint: true`):

| Tool | Backend call | Notes |
|---|---|---|
| `portfolio_summary(scope)` | `GET /portfolio?scope=` | totals, day change, XIRR; holdings trimmed to symbol, broker, qty, value, pnl% |
| `holding_detail(symbol)` | `GET /stocks/{symbol}`, `GET /stocks/{symbol}/fundamentals`, `GET /stock-transactions?symbol=` | |
| `fund_detail(code)` | `GET /mf/{code}` | drop `navs` except last 30 |
| `price_history(symbol, days)` | `GET /prices/{symbol}?from=` | downsample to ≤ 60 points |
| `exposure(scope)` | `GET /portfolio/exposure` | sectors, caps, top 20 companies |
| `movers()` | `GET /portfolio/insights` | month-to-date movers, drop from peak |
| `benchmarks()` | `GET /portfolio/benchmarks` | |
| `tax_summary()` | `GET /tax` | |
| `sips()` | `GET /sips` | |
| `search_security(q)` | `GET /securities/search?q=` | |
| `market_status()` | `GET /status` | prices as of, live, ICICI session |

- `mcp/test_stocklens_mcp.py`: plain-assert self-checks (project style) that call each tool against a stub HTTP
  server or a recorded JSON fixture.
- Docs: add `mcp/CLAUDE.md` (what it is, rules: HTTP only, no secrets, compact output) and a line in root `CLAUDE.md`.

### 1b. Hermes install (user runs, as `drunkencloud`, on the VM)

1. Installer from the official docs (knowledge file). It brings its own Python 3.14/Node under `~/.hermes`; it does not
   touch system Python 3.10 or the app's venvs.
2. `hermes model` → provider from decision D1. Set a monthly spend cap on the provider's dashboard.
3. Telegram: create a bot with @BotFather; `hermes gateway setup`; set `TELEGRAM_ALLOWED_USERS=<user's numeric id>`
   so nobody else can use it.
4. Tools: `hermes tools` → disable terminal, code execution, file write, browser. Keep memory, skills, web search,
   cron, and MCP. Add `approvals.deny` patterns as a backstop (`cat *.env*`, `*psql*`, `*/trading/.env*`).
5. MCP: in `~/.hermes/config.yaml`:

   ```yaml
   mcp_servers:
     stocklens:
       command: "/home/drunkencloud/trading/mcp/.venv/bin/python"
       args: ["/home/drunkencloud/trading/mcp/stocklens_mcp.py"]
       env:
         STOCKLENS_API: "http://127.0.0.1:8000/api"
       timeout: 60
   ```
   Check with `hermes mcp test stocklens`.
6. Context file for the agent's persona/rules (Hermes "context files" / `SOUL.md`; see knowledge file). Content:
   it's a portfolio assistant for one person in India; amounts in ₹ with Indian grouping; times in IST; facts first,
   sources named; no buy/sell recommendations or price predictions (unless decision D2 says otherwise); orders only
   by proposal when the user asks.
7. Run the gateway as a user systemd unit. Add `deploy/systemd/hermes-gateway.service` (mirror
   `stocklens-backend.service`; `ExecStart=%h/.hermes/bin/hermes gateway start` or the path the installer prints;
   `Restart=on-failure`; `MemoryMax=1500M`). `deploy/deploy.sh` already links `deploy/systemd/*`. Do not let deploy
   restart it on every deploy.

### Phase 1 checks

- `hermes mcp test stocklens` lists every tool.
- In Telegram: "what's my portfolio worth?", "how much small cap do I have?", "when is my next SIP?" all answer from
  tools, with correct numbers (compare with the web page).
- A message from another Telegram account gets no answer.
- Asking the agent to `cat ~/trading/.env` is refused (no terminal tool).
- `free -h` with the gateway idle leaves > 1.5 GB available.

## Phase 2: alerts that cost nothing until something happens

Backend first, so the web page and the agent read the same facts.

1. New table (migration `013_alerts.sql`):
   `alerts (id uuid pk, kind text, symbol text, title text, body text, data jsonb, created_at timestamptz default now(), delivered_at timestamptz)`
   with a unique key on `(kind, symbol, created_at::date)` so the same alert isn't raised twice a day.
2. Pipeline job `jobs/scan_alerts.py` (no LLM, Postgres only), run at the end of every `fetch_live` and `fetch_prices`:
   - holding's price down ≥ X% today (default 4%) or ≥ Y% from its 52-week high (default 20%), first time only;
   - portfolio value down ≥ 2% today;
   - SIP instalment added, or waiting for NAV more than 3 days.
   Thresholds in a `alert_settings` row or constants; plain-assert tests for the rules.
3. News and filings job `jobs/fetch_news.py` (no LLM), every 30 min in market hours plus once at 18:00, for held
   stocks only: BSE corporate announcements and/or Google News RSS per company name. **Verify both endpoints live
   first** (BSE's API needs browser-like headers; NSE's site needs cookies and is flaky, avoid it). Store in
   `news_items (id, symbol, source, title, url, published_at, seen bool)`, unique on url. Insert an `alerts` row of kind
   `news` per new item.
4. Backend: `GET /api/alerts?undelivered=1` and `POST /api/alerts/{id}/delivered`. MCP tools `alerts(undelivered)` and
   `news(symbol, days)`.
5. Hermes cron jobs (create with `hermes cron create`, timezone `Asia/Kolkata`):
   - **Price alerts, no-agent mode**, every 5 min Mon–Fri 09:20–15:40: script `mcp/alert_feed.py` prints one line per
     undelivered price alert and marks them delivered; prints nothing otherwise (empty stdout = silent tick).
   - **News digest, agent mode with a script gate**, every 30 min in market hours: the gate script prints
     `{"wakeAgent": false}` when there are no undelivered news alerts; otherwise the agent summarises them in plain
     words for the holdings involved (facts and source links, no predictions) and marks them delivered.
   - **Morning brief** 09:00 and **evening wrap** 16:00, agent mode: holdings moves, news, SIPs due. Pin a cheap model
     and low reasoning effort for these jobs.

### Phase 2 checks

- Unit tests for the alert rules and the dedupe key.
- Force an alert (insert a fake `alerts` row) → one Telegram message within 5 min, none on the next tick.
- With no news, the digest job does not call the model (check Hermes usage: `/usage` or the provider dashboard).

## Phase 3: order proposals (no execution yet)

1. Migration `014_order_proposals.sql`:
   `order_proposals (id uuid pk, created_at, confirm_code text, confirmed_at timestamptz, source text  -- 'agent'|'web', broker text check (broker='ICICI'), symbol text, exchange text check (exchange='NSE'), side text check (side in ('buy','sell')), quantity int check (quantity>0), limit_price numeric not null, product text check (product='cash'), reason text, status text  -- 'pending'|'approved'|'rejected'|'expired'|'placed'|'failed', expires_at timestamptz, decided_at, broker_order_id text, broker_response jsonb)`.
2. Backend `routers/orders.py`:
   - `POST /orders/proposals` validates: symbol exists and is tracked; limit price within ±3% of the latest price;
     today's placed + approved + pending buy value plus this order ≤ **₹20,000** (constant `DAILY_ORDER_LIMIT`, IST day);
     sell quantity ≤ ICICI holding. Sets `expires_at = now() + 15 min` and a random 6-digit `confirm_code`.
   - **Telegram confirmation (step 1)**: the proposal reply on Telegram shows the order and its code. The user types the
     code back; the agent calls MCP `confirm_order(id, code)` → `POST /orders/proposals/{id}/confirm` which checks the
     code and sets `confirmed_at`. The code proves the person typed it, not the model: the model can't see it before
     the user does if the proposal tool returns it only inside the message sent to Telegram. **Verify** Hermes lets a
     tool's output be delivered to the chat without entering the model's context; if not, send the code with a
     direct Telegram Bot API call from the backend (bot token in the backend `.env`) and never return it to the agent.
   - **Website approval (step 2)**: `approve` refuses unless `confirmed_at` is set and the proposal hasn't expired.
   - `GET /orders/proposals?status=pending`.
   - `POST /orders/proposals/{id}/reject`.
3. MCP tool `propose_order(symbol, side, quantity, limit_price, reason)` → returns the proposal and the page link
   (`https://investlens.duckdns.org/orders/`). In `config.yaml` exclude nothing, but set this server's tool
   description to say approval happens in the web page.
4. Frontend `/orders/` page: pending proposals with live price, value, holding after the trade, limits used today,
   Approve and Reject buttons; history below. No order is placed in this phase: Approve only marks it `approved`.

### Phase 3 checks

- Proposals outside limits are refused with a clear reason (tests for each rule), including the ₹20,000/day cap.
- Website approval without Telegram confirmation is refused (test); a wrong code is refused and 5 wrong codes expire it.
- An expired proposal can't be approved.
- Telegram: "buy 2 ITC at 400" → proposal appears on `/orders/`, nothing else happens.

## Phase 4: execution on approval (ICICI only)

Zerodha and Groww aren't connected (Kite Connect is a separate paid API; not in scope). ICICI orders go through
Breeze, which already works from this VM's static IP.

1. Read the SEBI/NSE retail algo framework (effective 1 Apr 2026) and ICICI's Breeze notice for it before writing
   code: static IP (have it), 2FA/session (the daily login), order-type limits (reports conflict on market orders, so
   use **limit orders only**), any algo/order tagging Breeze now requires. Record what you find in root `CLAUDE.md`.
2. `POST /orders/proposals/{id}/approve` (backend): re-check every limit and the ±3% price band against a fresh quote,
   check `ORDERS_ENABLED == "1"` in the environment, then call Breeze `place_order` with
   `stock_code=<Breeze code from securities>`, `exchange_code="NSE"`, `product="cash"`, `action=side`,
   `order_type="limit"`, `price`, `quantity`, `validity="day"`. The signature is in the knowledge file. **The backend
   must not import pipeline code** (rule 3), so either add a minimal Breeze call in the backend reading the session
   from `breeze_session`, or spawn a one-shot pipeline job `place_order --proposal <id>` and poll its result. Prefer
   the job: it keeps Breeze in the pipeline.
3. Store the broker order id and response; poll `get_order_detail` until complete/rejected; on fill, insert the
   `stock_transactions` row (broker ICICI, date, qty, price) so holdings update.
4. Kill switch: `ORDERS_ENABLED` unset by default. The Data page shows its state. Proposals can still be made with
   it off (they just can't be approved).
5. Audit: never delete proposals; every state change has a timestamp.
6. Never: no auto-approval, no cron job that confirms or approves, no YOLO/`approvals.mode: off` covering the order
   tools. `confirm_order` and the approve route must refuse calls from cron sessions (Hermes passes the session type
   to tools; verify, otherwise the code check above is the guard).

### Phase 4 checks

- With `ORDERS_ENABLED` unset, Approve returns 409 and nothing is sent to Breeze (test).
- Breeze call is mocked in tests; parameters asserted exactly.
- The **user** places the first real order themselves: one share of a cheap stock, approved by them on the page. The
  implementer never approves or places an order.

## Cost control (all phases)

- One provider key, spend cap on the provider dashboard.
- Cron jobs: pinned cheap model, `reasoning-effort low`; script gates so quiet periods cost nothing.
- MCP tools return trimmed JSON; keep the active toolset small (`hermes tools`).
- `hermes pause` stops all cron jobs at once if something misbehaves.
