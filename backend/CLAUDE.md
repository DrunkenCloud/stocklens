# backend/

FastAPI, plain SQL via psycopg3 with a dict-row pool (`db.py`); routes return rows directly and
FastAPI encodes Decimal/date. No ORM.

- Every route under `/api` (`main.py` includes each router with `prefix="/api"`).
- One router per resource in `routers/`; pure logic in `services/` with plain-assert self-checks
  run as `.venv/bin/python -m services.test_portfolio` (from `backend/`). No pytest.
- Background work goes through `jobs.spawn_job(name, extra_args, trigger)`: creates the `job_runs`
  row, then detaches `pipeline/run_job.sh ... --run-id N`. Never import pipeline code.
- Single user: `DEFAULT_USER_ID = 00000000-0000-0000-0000-000000000001` (seeded by migration 001).
- Holdings come from `stock_transactions` / `mf_transactions` via `holdings.py`; writes re-validate the ledger (no overselling, 400).
- `db.py` needs `DATABASE_URL` in the environment (no dotenv here).
- Every non-GET request needs header `X-StockLens: 1` (middleware in `main.py`; `/api/cb/*` exempt). The site's basic
  auth is sent by browsers on cross-site requests too, so this header is the CSRF guard: a foreign page can't add it
  without a CORS preflight, which only `localhost:3000` passes. `frontend/src/lib/api.ts` sends it; any new client
  (scripts, the future MCP server) must too.
