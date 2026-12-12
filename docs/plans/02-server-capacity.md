# Plan 2: Server capacity

## What the VM is (measured 12 Dec 2026)

| | |
|---|---|
| Azure size | `Standard_B2ats_v2`, Central India. 2 burstable vCPUs (AMD), **1 GiB RAM** (841 MiB usable) |
| Memory | 467 MiB used, ~170 MiB available, 1 GiB swapfile with ~140 MiB in use. No memory pressure recorded |
| Disk | 29 GB, 23 GB free |
| Load | ~0.1 average, mostly idle |
| OS | Ubuntu 22.04, system Python 3.10. No passwordless sudo for `drunkencloud` |

Largest processes: uvicorn backend ~210 MB RSS (single worker), PostgreSQL 14 ~250 MB across its processes
(`max_connections = 100`, `shared_buffers = 128MB`, defaults), journald 52 MB, Caddy 27 MB, fail2ban 20 MB, snapd 19 MB,
multipathd 28 MB, walinuxagent ~38 MB. Docker is installed but disabled.

## Verdict: resize, don't migrate

The app is already light: one FastAPI process, Postgres, Caddy, and short-lived jobs. Rewriting it to something
"lighter" would save maybe 150 MB. Hermes alone is a Python 3.14 + Node.js runtime with a gateway process, MCP child
processes and an SQLite session store; expect several hundred MB, plus spikes. Guides report running it comfortably on
2 vCPU / 8 GB. It does not fit next to the app in 1 GB.

**Resize the VM to 4 GB** (the user does this in the Azure portal: VM → Size; it reboots). Candidates in the same
family: `Standard_B2als_v2` (2 vCPU, 4 GiB) or `Standard_B2s` (2 vCPU, 4 GiB). Check current prices for Central
India on the Azure pricing page before choosing; a 4 GB B-series costs a few times the current size. The static public IP
must stay the same, because ICICI only accepts API calls (and, under SEBI's April 2026 rules, orders) from the
registered static IP. Confirm the IP is a *static* Azure public IP before resizing.

Do not move the LLM onto this VM. Hermes calls a hosted model over HTTPS; nothing runs a model locally.

## Trims (written: `deploy/vm_trim.sh`, run by the user with sudo)

The user runs `deploy/vm_root.sh` themselves (root). Add idempotent steps:

1. Postgres: the app uses one pool plus a few job connections. Set in a drop-in
   `/etc/postgresql/14/main/conf.d/stocklens.conf`: `max_connections = 30`. Leave `shared_buffers` at 128MB after the
   resize (lower it to 64MB only if staying on 1 GB). Restart postgresql.
2. Remove services the VM doesn't use (check first, each must be unused):
   - `snapd`: run `snap list`. If only core snaps are listed, `apt purge snapd`.
   - `multipathd`: Azure VMs with one managed disk don't need multipath. `systemctl disable --now multipathd multipathd.socket`.
   - `packagekit`: `systemctl mask packagekit` (unattended-upgrades still installs security updates).
   - Keep: `walinuxagent` and `hv-kvp-daemon` (Azure needs them), `unattended-upgrades`, `fail2ban`, `chrony`.
3. journald: `SystemMaxUse=200M` in `/etc/systemd/journald.conf.d/size.conf`.
4. Swap: grow `/swapfile` to 2 GB (it is a safety net, not capacity).
5. Linger for user services is already on (`Linger=yes`, checked 12 Dec 2026), so Hermes's user service will survive logout.

## Checks

- After the resize: `free -h` shows ~3.8 GiB total; `curl -s 127.0.0.1:8000/api/status` is OK; the public IP is unchanged
  (`curl -s ifconfig.me` from the VM equals the IP registered on the ICICI developer portal).
- After the trims: `systemctl --failed` is empty; StockLens pages load; the next scheduled jobs succeed (Data page).
