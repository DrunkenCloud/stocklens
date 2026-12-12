# Plan 1: ICICI login on the Holdings page

## Goal

The user logs in to ICICI from the Holdings page (`/`). The prompt shows **only when today's session is not valid**.
Today the button lives on the Data page (`/admin`), and on Holdings only in the empty state.

## Facts

- Session state: `useStatus()` in `frontend/src/lib/queries.ts` returns `status.breeze.state`. `"valid"` means logged in
  today; other values mean not logged in. Labels for each state: `SESSION_TEXT` in `frontend/src/app/admin/page.tsx`.
- Login action: `loginToIcici()` exported from `frontend/src/components/status-banner.tsx` (opens ICICI's login URL).
- Holdings header: `frontend/src/app/page.tsx`, the block with `<h1 className="text-lg font-medium">Holdings</h1>`. It
  already reads `status` and shows "Prices as of …, from Yahoo" when not logged in.
- Design rules: `frontend/CLAUDE.md` (bordered panels, colour only for gain/loss and broker identity; ICICI's colour is
  `broker-icici`, used by `Strip tone="warn"` in `status-banner.tsx`).

## Steps

1. In `frontend/src/app/page.tsx`, add a compact strip directly under the page header row, rendered when
   `status && status.breeze.state !== "valid"`. Content, one line:
   - text: "Not logged in to ICICI today. Prices come from Yahoo (about 15 min behind in market hours)."
   - a `Button size="sm"` "Log in to ICICI" that calls `loginToIcici`.
   - style: `rounded-md border border-broker-icici/40 bg-broker-icici/10 px-3 py-2 text-sm`, flex row, wraps on mobile.
2. Remove the duplicate button from the empty state (`{status?.breeze.state !== "valid" && <Button onClick={loginToIcici}>…`),
   since the strip now covers it.
3. Leave the Data page's "ICICI connection" panel as it is (it also offers "Log in again").
4. Do not change the nav unless the user confirms decision D5 in `README.md`.

## Checks

- `cd frontend && npx tsc --noEmit && npx eslint src && npm run build`
- Run locally (`README.md` → Run locally; dev frontend must be on port 3000, CORS allows only that). With no valid
  session in `breeze_session`, the strip shows on `/`; insert a valid row (or mock `useStatus`) and it disappears.
- Mobile width (375px): the strip wraps, button stays tappable.
