# Knowledge for the Hermes agent work

Gathered 12 Dec 2026. Hermes releases often, so re-check anything marked (verify) against the live docs before relying on it.

## Hermes Agent

- Open source by Nous Research: `github.com/NousResearch/hermes-agent`. Latest release seen: **v1.0.2** (11 Dec 2026).
  Official docs: `hermes-agent.nousresearch.com/docs` (the repo's homepage field is `hermesagent.com`; the docs URL
  redirects there). The docs source is also in the repo under `apps/docs/content/en/` (read with
  `gh api repos/NousResearch/hermes-agent/contents/apps/docs/content/en/<path>`).
- Install (Linux): `curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash` (verify). It brings its own
  pinned **Python 3.14**, Node.js, npm/pnpm, ripgrep and FFmpeg, and installs under `~/.hermes`. Non-sudo/service-user
  installs are documented (`getting-started/installation.md`, "Non-Sudo / System Service User Installs"): needs
  `libatomic.so.1` for the managed Node (an admin installs it), and `loginctl enable-linger` for a user service.
- Key commands: `hermes` (chat), `hermes model`, `hermes tools`, `hermes config set/get`, `hermes gateway setup`,
  `hermes gateway start`, `hermes doctor`, `hermes update`, `hermes mcp add/test`, `hermes cron create/edit/run`,
  `hermes pause` / `hermes resume` (global stop for scheduled runs).
- Providers: Nous Portal, OpenRouter, OpenAI, Anthropic, any OpenAI-compatible endpoint; switch with `hermes model`.
  Needs a model with ≥ 64k context (third-party guides; verify).
- Memory: agent notes and a user profile as small text files under `~/.hermes/memories/`; past sessions in SQLite
  (`state.db`) with full-text search. Skills: procedural memory, created and improved by the agent.
- No official RAM figure. A third-party VPS guide recommends 2 vCPU / 8 GB for gateway plus Docker isolation; without
  Docker sandboxes, 4 GB total on our VM is the working assumption. Measure after install.

### MCP config (`~/.hermes/config.yaml`), from `reference/mcp-config-reference.md`

```yaml
mcp_servers:
  <name>:
    command: "..."        # stdio
    args: []
    env: {}
    # or url: "..." + headers: {} for HTTP
    enabled: true
    timeout: 120          # per tool call, seconds (default 300)
    connect_timeout: 60
    tools:
      include: []
      exclude: []
    trust: full           # or "untrusted": every tool call needs user approval
```

`${VAR}` in values reads environment variables. `trust: untrusted` makes every call ask the user; YOLO mode and
`approvals.mode: off` skip that, so never rely on it alone for orders (hence the web-page approval in plan 3).

### Cron, from `user-guide/features/cron.md` and `guides/cron-script-only.md`

- `hermes cron create "<schedule>" "<prompt>" [--skill x] [--timezone Asia/Kolkata] [--model … --provider …] [--reasoning-effort low]`.
  Schedules accept cron syntax (`"*/5 9-15 * * 1-5"`) or phrases (`"every 2h"`). Jobs are stored in
  `~/.hermes/cron/jobs.json`; output is delivered to the origin chat or a configured target (Telegram).
- **No-agent mode**: a script runs on schedule and its stdout is sent verbatim, no LLM call.
  Exit 0 + empty stdout = silent tick. Exit 0 + `{"wakeAgent": false}` on the last line = silent (the same gate works
  for agent jobs with a pre-check script). Non-zero exit = an error alert is delivered.
- Each agent cron run starts a fresh session. The gateway process runs the scheduler, so the gateway must be running.

### Telegram, from `user-guide/messaging/telegram.md`

- Bot token from @BotFather → `TELEGRAM_BOT_TOKEN`; restrict with `TELEGRAM_ALLOWED_USERS=<numeric id>` (comma-separated).
  Both go in the agent's `.env` (under `~/.hermes`), never in this repo.

### Security, from `user-guide/security.md`

- `approvals.mode` controls prompts for dangerous commands; `/yolo` or `approvals.mode: off` bypasses them (don't).
- `approvals.deny`: glob patterns always blocked, even in YOLO. A fixed hardline blocklist also always applies.
- Scripts run through the code-execution tool can bypass command scanning, so for us: **disable terminal and code
  execution tools entirely** via `hermes tools`.

## Breeze (ICICI) order API, from the installed `breeze-connect` SDK

```
place_order(stock_code, exchange_code, product, action, order_type, stoploss, quantity, price, validity,
            validity_date, disclosed_quantity, expiry_date, right, strike_price, user_remark, ...)
get_order_detail(exchange_code, order_id)
get_order_list(exchange_code, from_date, to_date)
cancel_order(exchange_code, order_id)
get_portfolio_holdings(exchange_code, from_date, to_date, stock_code, portfolio_type)
get_trade_list(from_date, to_date, exchange_code, product_type, action, stock_code)
get_funds()
get_quotes(stock_code, exchange_code, expiry_date, product_type, right, strike_price)
```

Value strings for equity delivery are expected to be `exchange_code="NSE"`, `product="cash"`, `action="buy"|"sell"`,
`order_type="limit"`, `validity="day"` (verify against ICICI's Breeze docs). `stock_code` is the **Breeze code**
(`securities.breeze_code`, from SecurityMaster ShortName), not the NSE ticker (M&M → MAHMAH). Errors come back in the payload: use
`check_response()` like `pipeline/breeze_client.py`. Sessions die at midnight IST; orders need today's login.

## SEBI / NSE retail algo framework (from 1 Apr 2026)

Reported by broker blogs (Zerodha, Fyers, Kotak, Angel One); read the NSE circular before phase 4:

- Under 10 orders per second per exchange: no exchange registration needed for a self-built system, but orders must
  come from a static IP whitelisted against the API key (ours is the VM's IP).
- Market orders: sources conflict (converted to market-price-protection vs prohibited). Use limit orders only.
- Brokers may add their own limits; check ICICI's Breeze announcements.

## How others build trading agents (pattern, not standard)

- Assistants prepare orders; the person approves in the broker's own interface before execution (Webull, Pluang,
  PrimeXBT, Leverate).
- Keep order placement out of the model's tools; a separate executor enforces per-order and daily caps, symbol
  allowlists, and a kill switch, with an audit log (TradeGuard, TAS Guard write-ups).

## The VM (12 Dec 2026)

Azure `Standard_B2ats_v2`, 2 vCPU, 1 GiB RAM, Ubuntu 22.04, Python 3.10, PostgreSQL 14, Caddy, user systemd units for
StockLens. Details and the resize plan: [02-server-capacity.md](02-server-capacity.md).

## Sources

- [NousResearch/hermes-agent (GitHub)](https://github.com/NousResearch/hermes-agent), README and `apps/docs/content/en/*` read via the GitHub API
- [Hermes Agent docs](https://hermes-agent.nousresearch.com/docs)
- [DataCamp: Hermes Agent tutorial](https://www.datacamp.com/tutorial/hermes-agent)
- [Medium: Hermes Agent setup guide (VPS sizing)](https://medium.com/@0xmega/hermes-agent-the-complete-setup-guide-telegram-discord-vps-no-mac-mini-required-dda315a702d3)
- [dexio.wiki: Hermes setup, gateway and MCP](https://dexio.wiki/guides/hermes-agent-setup/)
- [Zerodha: SEBI algo trading regulations](https://zerodha.com/z-connect/business-updates/explaining-the-latest-sebi-algo-trading-regulations)
- [Fyers: SEBI rules for retail algo trading from 1 Apr 2026](https://support.fyers.in/portal/en/kb/articles/what-are-the-new-sebi-rules-for-retail-algo-trading-from-april-01-2026)
- [Kotak: NSE retail algo circular](https://www.kotaksecurities.com/investing-guide/articles/retail-algo-trading-rules-nse-circular)
- [Angel One: SmartAPI changes from 1 Apr 2026](https://www.angelone.in/news/market-updates/what-s-changing-in-angel-one-s-smartapi-access-from-april-1-2026)
- [Webull assistant prepares trades for approval](https://www.financemagnates.com/forex/brokers/webull-ai-assistant-can-now-prepare-trades-for-user-approval/)
- [Pluang: agents with human in the loop](https://apac.entrepreneur.com/business-news/pluang-brings-ai-agents-to-indonesias-booming-retail-trading-with-human-in-the-loop)
- [TradeGuard (lablab.ai)](https://lablab.ai/ai-hackathons/alpaca-ai-trading-agents-hackathon/breath/tradeguard)
- [TAS Guard MCP server](https://glama.ai/mcp/servers/intoApex/tas-guard)
