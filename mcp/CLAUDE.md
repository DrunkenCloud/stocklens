# mcp/: StockLens tools for the Hermes agent

MCP server (`stocklens_mcp.py`, official `mcp` SDK `FastMCP` + `httpx`). Stdio by default (Hermes on the same machine
starts it as a subprocess). With `MCP_HTTP_PORT` set it serves stateless streamable HTTP on 127.0.0.1 instead: on the VM
that is `stocklens-mcp.service` (port 8765), published by Caddy at `https://investlens.duckdns.org/mcp` behind the
site-wide basic auth, so Hermes can run on another machine.
Plan: `docs/plans/03-hermes-agent.md` (phase 1a, read-only).

## Rules

- HTTP only: every tool is a GET on the backend at `STOCKLENS_API` (default `http://127.0.0.1:8000/api`). Never import
  backend or pipeline code, never read `.env`, never touch Postgres.
- Read-only: tools carry `readOnlyHint`. A write tool (order proposals, phase 3) must send `X-StockLens: 1` (CSRF guard,
  `backend/CLAUDE.md`) and never place or approve an order.
- Compact output: the model pays for every token. `compact()` rounds floats to 2 places, drops nulls/empties and caps
  lists (`MAX_LIST`, extra items become "... N more"). `portfolio_summary` keeps only `HOLDING_FIELDS` per holding
  (~22k chars for 71 holdings instead of ~53k). `price_history` downsamples to 60 points; `fund_detail` keeps 30 NAVs.
- Tool descriptions go in `@mcp.tool(description=...)`, not docstrings (root rule 7). The model picks tools by them.
- Python 3.10 on the VM: no 3.11+ syntax.

## Setup

```
uv venv --python 3.12 mcp/.venv && uv pip install --python mcp/.venv/bin/python -r mcp/requirements.txt
mcp/.venv/bin/python mcp/test_stocklens_mcp.py
hermes mcp add stocklens --command "$PWD/mcp/.venv/bin/python" --args "$PWD/mcp/stocklens_mcp.py" --env STOCKLENS_API=http://127.0.0.1:8000/api
hermes mcp test stocklens
```

The test runs every tool against a stub HTTP server (plain asserts, prints `ok`).

Remote Hermes (another machine): put `STOCKLENS_BASIC_AUTH=<base64 of site user:password>` (`printf 'user:pass' | base64`)
in `~/.hermes/.env`, then in `config.yaml`:

```
mcp_servers:
  stocklens:
    url: https://investlens.duckdns.org/mcp
    headers:
      Authorization: "Basic ${STOCKLENS_BASIC_AUTH}"
```

claude.ai connector (works on mobile once added): Settings → Connectors → Add custom connector, URL
`https://investlens.duckdns.org/mcp`, sign-in method **API key** (Claude pre-selects OAuth after the 401), Send as
"Authorization (no prefix)", value `Basic <same base64>`. Claude Code: `claude mcp add -s user --transport http stocklens
https://investlens.duckdns.org/mcp --header "Authorization: Basic <same base64>"` (default scope is this project only).

- FastMCP bound to 127.0.0.1 turns on DNS-rebinding protection and answers 421 to any other `Host`. Caddy rewrites it
  (`header_up Host {upstream_hostport}`, in `deploy/vm_root.sh`); don't widen `allowed_hosts` instead.
- Connectors probe `/.well-known/oauth-*` first. Caddy lets those past the site password and answers 404 for all of
  `/.well-known/*`; before that, the 401 and the SPA's catch-all 200 HTML made claude.ai fail with "Sign-in required".
- `hermes mcp add --env K=V` stored `--env K=V` under `args` (v1.0.2); put `env:` in `config.yaml` by hand.

## Hermes gotchas (seen 12 Dec 2026, Hermes v1.0.2)

- `hermes chat` goes through the long-running gateway, which reads keys from `~/.hermes/.env`, not the shell. A key
  exported only in `.zshrc` passes `hermes doctor` but chat fails with "No LLM provider configured".
- `model.provider` must be set (`hermes config set model.provider openrouter`); a bare `model.default` is not enough.
- `auxiliary.free_only: true` keeps Hermes' side tasks on free models; otherwise they fall back to a paid OpenRouter model.
- Messaging platforms default to a "full access" toolset that includes the terminal. Restrict them in `config.yaml`
  `platform_toolsets`, e.g. `discord: [stocklens, web, memory, clarify, todo, session_search]`.
- `hermes chat -t stocklens` limits a CLI session to these tools.
- Discord: Message Content and Server Members intents on; a private bot (Public Bot off) needs the install link set to
  None and a manual invite URL (`scope=bot+applications.commands&permissions=309237763136`). DMs need one shared server.
