# Plans: ICICI login on Holdings, server capacity, Hermes agent

Written 12 Dec 2026 for an implementing agent. Do the plans in order; each one ends with checks that must pass before
the next starts. Facts, config snippets and sources are in [hermes-knowledge.md](hermes-knowledge.md).

| # | Plan | Size | Who acts |
|---|---|---|---|
| 1 | [ICICI login on the Holdings page](01-icici-login-on-holdings.md) | small, frontend only | **done** 12 Dec 2026 (Screener and Data also moved into a "More" menu) |
| 2 | [Server capacity](02-server-capacity.md) | resize + trims | trims via `deploy/vm_root.sh` (user runs, root); VM resize only when Hermes starts |
| 3 | [Hermes agent](03-hermes-agent.md) | large, 4 phases | phase 1a **done** 12 Dec 2026 (`mcp/`); practising on the laptop over Discord DMs; rest on hold |
| 4 | [Daily email: transactions and tax](04-daily-report.md) | medium | agent; do this next |

## Ground rules for the implementer

- Read the root `CLAUDE.md` and the area `CLAUDE.md` files first. They hold the project's hard rules. Two of them change
  with plan 3, and the user has to confirm both changes (see "Decisions" below):
  - Rule 5 ("No LLM calls anywhere unless the user asks"): the user has asked, but only for the agent. LLM calls stay
    out of the backend and the pipeline; only Hermes calls a model.
  - Rule 1 ("Describe, don't advise"): see decision D2.
- No code comments or docstrings (`CLAUDE.md` rule 7). Put knowledge in `CLAUDE.md`/docs.
- The VM has **1 GB RAM**. Do not install Hermes until plan 2 is done.
- Never place a real order while building or testing. Plan 3 phase 4 ships with orders disabled (`ORDERS_ENABLED`
  unset); only the user turns it on, and only the user approves orders.
- Ask the user before commits, deploys, or anything that sends messages (memory: "ask permission to run commits").
- Every external API in these plans must be checked against a live response before code depends on it (see
  `pipeline/CLAUDE.md`). The docs quoted here were read on 12 Dec 2026; Hermes ships releases weekly.

## Decisions (user, 12 Dec 2026)

| # | Question | Decision |
|---|---|---|
| D1 | LLM provider and monthly budget | Practice: OpenRouter free `nvidia/nemotron-3-ultra-550b-a55b:free` (key limit $10). Final choice still open |
| D2 | Facts only, or opinions too? | Not decided; keep rule 1 (facts only) unless the user says otherwise |
| D3 | Where orders are approved | **Twice: first on Telegram, then on the website.** An order runs only after both |
| D4 | Order limits | **₹20,000 per day** total across approved orders. Limit orders only (SEBI 2026 rules) |
| D5 | Screener and Data in the main nav | Done: moved into a "More" menu |
| D6 | Autonomy | **Hermes never trades on its own.** No auto-approval, no YOLO for order tools, ever |
