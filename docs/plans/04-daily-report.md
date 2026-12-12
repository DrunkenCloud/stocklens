# Plan 4: Daily email: today's transactions and tax

## Goal

The daily email (`pipeline/jobs/daily_report.py`, Mon–Fri 19:45, button on the Data page) also tells the user:

1. **Every transaction recorded today**: stock/ETF and mutual fund buys and sells, including SIP instalments the
   `apply_sips` job added, with realised gain on each sale.
2. **Tax position for this financial year**: realised gains by type, the ₹1.25L equity LTCG exemption used, the
   estimated tax at current rates, and the next advance-tax due date when there is tax to pay.

Facts only (root `CLAUDE.md` rule 1). The email states amounts and rules; it never suggests selling or harvesting.

## How the report works today

- `main()` reads the backend over HTTP (`_get(path)` against `STOCKLENS_API`, default `http://127.0.0.1:8000/api`):
  `/portfolio?scope=all`, `/portfolio/benchmarks`, `/tax`, `/insights`. It never imports backend code (keep it so).
- `sections(data, today)` returns `(headline, [(title, [(label, value_text, sign_value)])])`; `render()` turns that
  into text + HTML. Add new sections by returning more tuples; `render` needs no change unless a section needs a table.
- Tests: `pipeline/jobs/test_daily_report.py` (plain asserts on `sections`). Extend them.

## Steps

### 1. Backend: `GET /api/transactions/day?date=YYYY-MM-DD` (default today)

New route in `backend/routers/portfolio.py` (or a new `routers/transactions.py`, included in `main.py`). Returns one
list, newest first, from both ledgers, for entries **dated** that day **or created** that day (catches entries typed
in late for an earlier date; mark those `"entered_today": true`, `"date"` is the trade date):

```json
[{"kind": "stock|etf|mf", "side": "buy|sell", "name": "...", "symbol": "...", "broker": "ICICI",
  "quantity": 1.068, "amount": 200.0, "price": 187.2, "date": "2026-12-15", "sip": true, "entered_today": false,
  "realised_gain": null}]
```

- Stocks: `stock_transactions` joined to `companies` for name/kind; `amount = quantity * price`.
- Funds: `mf_transactions` joined to `mf_schemes` (use `holdings.scheme_label`); `price = amount / units`;
  `sip = EXISTS (SELECT 1 FROM mf_sip_instalments WHERE transaction_id = t.id)`.
- `realised_gain` for sells: from the FIFO result the tax route already builds (`services/tax.py`, `fifo(txs)` →
  `realised` rows have `sell_date`, `proceeds`, `cost`, `key`). Sum `proceeds - cost` for rows matching the sale's key
  and date. Reuse; don't recompute FIFO differently.
- Plain-assert test in `backend/services/` for the pure part (matching realised rows to sales).

### 2. Backend: estimated tax in `/api/tax`

Extend `tax_report()` in `backend/services/tax.py` with an `estimate` block, pure and tested:

- Equity-taxed (`tax_class` equity, incl. equity funds and equity ETFs): short-term × 20%; long-term above the
  remaining exemption × 12.5%. Net ST losses against ST gains first, then LT; LT losses only against LT (Indian set-off
  rules for capital gains; check `services/tax.py` already buckets by class and term).
- Gold/silver ETFs and other non-equity funds held long enough for LT: 12.5% (no exemption). Their ST gains, and debt
  funds bought from Apr 2023 (always ST), are taxed **at the user's income slab**: report the amount, not a rupee
  tax figure (we don't know the slab). Show "taxed at your slab".
- Add 4% health and education cess on the computed tax. Leave surcharge out and say so.
- `advance_tax`: Indian advance-tax dates are 15 Jun (15%), 15 Sep (45%), 15 Dec (75%), 15 Mar (100%) of the year's
  tax; capital gains that arise after a date are only due from the next date. Return the next due date and the
  cumulative share due by then, computed only from gains realised so far. Keep it a plain fact ("by 15 Mar, 100% of tax
  on gains realised so far is due"), no penalty maths.
- Confirm the rates in `services/tax.py` match root `CLAUDE.md` (Tax section: ST 20%, LT 12.5% above ₹1.25L/FY) before
  coding; that file is the source of truth.

### 3. Report sections (`pipeline/jobs/daily_report.py`)

Add `"transactions": _get("/transactions/day")` to `data` in `main()`, then in `sections()`:

- **"Today's transactions"** (only if any): one row per entry:
  `"Bought 1.068 units of ICICI Prudential Technology Fund (ICICI, SIP)"` → `"₹200 at ₹187.20"`; sells add
  `"gain +₹1,234"` (sign colour via the third tuple value). Entries typed today for an earlier date get
  `"(entered today, dated 3 Dec)"`. Footer row: total bought, total sold.
- **"Tax this year (FY 2026–27)"**, always shown:
  - realised short-term / long-term equity gains, other gains;
  - exemption used `₹x of ₹1,25,000`;
  - estimated tax `₹y` (with cess), slab-taxed amount if any;
  - `Next advance-tax date: 15 Mar, 100% of tax on gains so far due` when estimated tax > 0;
  - first day of each FY and the 10 days before 31 Mar: one line saying the year's realised totals reset/close on 31 Mar.
- Keep "Turning long-term in the next N days" as it is.

### 4. Tests and docs

- `pipeline/jobs/test_daily_report.py`: transactions section (buy, SIP, sell with gain, late entry), tax section
  with and without tax due, sections absent when empty.
- `backend/services/test_tax.py` (or the existing tax test module): estimate maths, set-off, exemption, cess, advance-tax
  dates around 15 Jun/Sep/Dec/Mar.
- Root `CLAUDE.md`: daily email line now mentions transactions and tax estimate; Tax line mentions cess and
  advance-tax dates.

## Checks

- `cd backend && .venv/bin/python -m services.test_tax` (and the other service tests) pass.
- `pipeline/.venv/bin/python -m pipeline.jobs.test_daily_report` passes.
- Locally: add a buy and a sell dated today, run `pipeline/run_job.sh jobs.daily_report --force` with `GMAIL` unset or
  pointed at a test inbox (check how `send()` behaves first; never send to the user's inbox from a dev run without
  asking), and read the rendered text.
- After deploy, the user presses "Send daily report now" on the Data page (it's under More → Data).
