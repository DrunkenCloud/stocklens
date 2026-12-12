# StockLens

A personal portfolio and stock research tool for one investor in Indian markets.

It brings holdings from ICICI Direct, Zerodha and Groww into one place: stocks, ETFs and mutual funds. It also shows
what those holdings really add up to. The tool describes your numbers; it never tells you what to buy or sell.

## What it does

- **Holdings**: one view across brokers, built from your dated buys and sells. Shows average cost, gains and XIRR.
- **SIPs**: add a monthly SIP once, and each instalment is entered for you at that day's NAV.
- **Money over time**: what you put in compared with what it was worth, over any preset or custom date range.
- **Index comparison**: what your money would have earned in Nifty 50, Sensex and other indexes if you had put the
  same amounts in on the same dates.
- **Exposure**: looks inside every fund and ETF. Shows the companies you really own, plus splits by asset, sector
  and market cap (large/mid/small, per AMFI), and how much your funds overlap.
- **Tax**: short-term and long-term gains by lot, under the current Indian rules.
- **Research**: search across every NSE/BSE stock, stock pages with prices and fundamentals, and a screener.
- **Live prices** every 5 minutes in market hours, plus an evening email summary on trading days.

## Stack

FastAPI + PostgreSQL + Next.js (static export). Prices come from ICICI Breeze, with Yahoo Finance when you're not
logged in to ICICI. Fundamentals and indexes come from Yahoo, fund NAVs from AMFI, and fund portfolios from published
AMC disclosures. Background jobs are plain Python scripts run by systemd timers; job history is a Postgres table.

## Run locally

```sh
cp .env.example .env            # fill in DATABASE_URL (Breeze/Gmail keys optional)
docker compose up -d db
uv venv --python 3.12 pipeline/.venv && uv pip install --python pipeline/.venv/bin/python -r pipeline/requirements.txt
uv venv --python 3.12 backend/.venv  && uv pip install --python backend/.venv/bin/python  -r backend/requirements.txt
pipeline/.venv/bin/python db/migrate.py --seed

cd backend && set -a && . ../.env && set +a && .venv/bin/uvicorn main:app --port 8000
cd frontend && npm install && npm run dev
```

Open http://localhost:3000. The **Data** page runs any background job on demand.

## Deploy

`bash deploy/deploy.sh` builds the frontend, syncs the repo to the VM, runs migrations and restarts the services.
It has to run on the VM, because ICICI's API only accepts calls from that IP.

## More

- [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md): how the data flows, jobs, sources and their quirks.
- `CLAUDE.md` files: conventions for working on each part of the code.
