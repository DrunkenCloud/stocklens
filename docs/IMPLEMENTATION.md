# StockLens: implementation notes

## Layout

| Path | What |
|---|---|
| `backend/` | FastAPI app, every route under `/api`. Plain SQL via psycopg3, no ORM. Pure logic lives in `services/`. |
| `pipeline/` | Standalone jobs (`pipeline/run_job.sh jobs.<name>`). Each run is recorded in `job_runs` with a log in `pipeline/logs/`. |
| `frontend/` | Next.js App Router, static export served by Caddy. Data via TanStack Query hooks in `src/lib/queries.ts`. |
| `db/` | Numbered SQL migrations, applied by `db/migrate.py`. |
| `deploy/` | `deploy.sh`, systemd units and timers, `vm_root.sh` for root-level VM setup. |

The backend never imports pipeline code. It starts jobs as detached subprocesses (`backend/jobs.py`). Jobs that need
backend numbers (the daily email) call its HTTP API.

## Holdings and returns

- Holdings are ledgers: `stock_transactions` and `mf_transactions` hold dated buys and sells for each broker.
- `backend/services/ledger.py` derives positions (average cost), realised gains, XIRR, and the invested-vs-value series
  behind "Your money over time".
- **SIPs** (`mf_sips`) add their monthly buys automatically. After each NAV load, `apply_sips` adds one entry per due
  date at the first NAV on or after it (the next business day's on holidays). Units are amount less 0.005% stamp duty,
  divided by NAV. `mf_sip_instalments` remembers which months were handled, so deleted entries stay deleted and
  instalments you entered by hand are matched instead of repeated.
- Entries without a date stay in holdings but are left out of XIRR and the growth chart; the UI says how much is left out.
- `/portfolio/growth?start=&end=` returns that series for any date range (`days=` still works).
- **Index comparison** (`services/benchmark.py`) replays every dated buy and sell into each index, giving a
  "same money, same days" XIRR.
- **Tax** (`services/tax.py`) uses FIFO lots per holding and broker, under the rules in force since 23 Jul 2024.

## Prices

- **Daily** (`fetch_prices`, 19:00): Breeze while today's ICICI session is valid, Yahoo otherwise. Yahoo also fills any
  symbol or day Breeze returns empty. `pipeline/splits.py` then fixes splits Breeze hadn't adjusted for.
- **Live** (`fetch_live`, every 5 minutes in market hours): 1-minute bars for held symbols, merged into today's
  `daily_prices` row. The evening run replaces that row with the official daily bar.
- **ICICI login**: each day's login sends ICICI's callback to `/api/cb/<token>`, which stores the session in
  `breeze_session` and starts `sync_icici`.

## Exposure (look-through)

`backend/services/exposure.py` spreads each fund's value across its latest published portfolio:

- **Portfolios**: `refresh_fund_portfolios` (Wed/Sun) downloads them from the public `fund-holdings-data` repo, which
  is parsed from AMC monthly disclosures.
- **Sectors**: AMFI industry names are grouped into ~12 macro sectors via `services/sectors.py`. Labels missing from
  that table show as "Unclassified".
- **Market cap**: `stock_caps` holds AMFI's half-yearly market cap list. The top 100 companies are large cap, the next
  150 mid cap, the rest small cap. The same job loads a newer list when one is out (early Jan/Jul). Equity not in the
  list shows as *not ranked*, foreign holdings as *overseas*, funds with no published portfolio as *not published*.
- **Overlap** between two funds is the sum of the smaller weight of each stock they both hold.

## Jobs and timers (Asia/Kolkata)

| Job | When |
|---|---|
| `fetch_live` | Mon–Fri every 5 min, 09:20–15:40 |
| `fetch_prices` | Mon–Fri 19:00 |
| `daily_report` | Mon–Fri 19:45 (skips holidays) |
| `refresh_mf` (AMFI NAVs, then SIP instalments) | daily 23:30 |
| `refresh_fund_portfolios` (+ market cap list) | Wed, Sun 04:00 |
| `refresh_securities` | Sun 02:00 |
| `fetch_fundamentals` | Sun 03:00 |

Exit code 75 records a run as *skipped*: no session, market closed, or already sent. Every job is idempotent and
safe to re-run.

## Sources and their quirks

- **Breeze**: stock codes differ from NSE tickers (M&M → MAHMAH); the SecurityMaster file maps them. Sessions die at
  midnight IST. "No Data Found" means zero rows, not an error. BSE-only stocks need `get_historical_data_v2`.
- **Yahoo**: `{SYMBOL}.NS` / `.BO`. Read `history(auto_adjust=False)`; percentage fields are scaled inconsistently
  (see root `CLAUDE.md`).
- **AMFI NAVs**: `portal.amfiindia.com/spages/NAVAll.txt`.
- **AMFI market cap list**: `AverageMarketCapitalization{30Jun|31Dec}{YYYY}.xlsx`, served from either
  `portal.amfiindia.com/spages/` or `www.amfiindia.com/Themes/Theme1/downloads/`. The category column is read by its
  header.

## Hosting

- An Azure VM runs Caddy (HTTPS, a site-wide password everywhere except the ICICI callback), plus user-level systemd
  units: `stocklens-backend` and `stocklens-job@<job>` with their timers.
- `deploy/deploy.sh` needs no sudo. Root-level setup is in `deploy/vm_root.sh`.
- Logs: `journalctl --user -u stocklens-backend`, and `pipeline/logs/` for job runs.
