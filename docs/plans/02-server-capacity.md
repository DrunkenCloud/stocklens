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

## Azure account and money (checked 12 Dec 2026)

Subscription: **Azure for Students** (offer `MS-AZR-0170P`). It has a spending limit and no cost API (Cost Management
returns "offer not supported"), so the credit balance is only visible in the portal (Subscription → Overview, or the
Azure for Students / sponsorships balance page). Terms: US$100 credit, valid 12 months; when the credit runs out or the
12 months end, Azure **disables the subscription** (the VM stops: site down, no prices, no email). It can be renewed
once a year while still a verified student; otherwise upgrade to pay-as-you-go to keep the resources.

Resources (resource group `meow-meow_group`, Central India, zone 1):

| Resource | What | Cost/month (list price) | Keep? |
|---|---|---|---|
| `dresrosa` | VM `Standard_B2ats_v2`, created 2 Nov 2025 | $11.24 | yes |
| `dresrosa_OsDisk_1_…` | 30 GB Premium SSD (P4) | $5.28 | yes; could be Standard SSD E4 ($2.64) |
| `dresrosa-ip` | Standard static IPv4 `135.235.195.168` | $3.65 | **yes**: ICICI is registered to this IP |
| `dresrosa-nsg`, `vnet-centralindia`, `dresrosa400_z1` | network | free | yes |
| `Something` + `SecurityInsights(something)` | Log Analytics workspace with Microsoft Sentinel, created Apr 2026, 0 bytes ingested | ~$0 | delete (user to confirm) |
| `kv-shopeasy` (group `Websites`, South India) | Key Vault from another project | ~$0 | user's call |
| `NetworkWatcher_centralindia` | auto-created | free | yes |

Current total ≈ **$20/month**, so $100 of credit lasts about 5 months: likely less than the 12-month credit period.

Regional quota: 6 vCPUs, 2 in use. Linux prices in Central India (pay-as-you-go, 730 h):

| Size | vCPU / RAM | VM $/month | With disk + IP |
|---|---|---|---|
| B2ats_v2 (now) | 2 / 1 GB | 11.24 | ~20 |
| **B2als_v2** | 2 / 4 GB | 24.67 | ~33 |
| B2s | 2 / 4 GB | 32.70 | ~42 |
| B2as_v2 | 2 / 8 GB | 35.92 | ~45 |
| B2ms | 2 / 8 GB | 65.41 | ~74 |

Credit on 12 Dec 2026: **$30 left of $100**, offer ends **27 Apr 2027**. At ~$17–20/month the credit runs out around
**late January 2027**, well before the offer ends. DigitalOcean no longer has a student offer (user, 12 Dec 2026).

Done 12 Dec 2026: database backup at `~/stocklens-backups/stocklens-2026-12-12.dump` on the user's machine; OS disk
switched to Standard SSD (E4); Sentinel workspace and solution deleted. Monthly cost now ≈ $17.5.

Plan:

1. Done: credit checked (above).
2. Now (no Hermes): stay on B2ats_v2. Optional saving: OS disk Premium P4 → Standard SSD E4 (−$2.64/month, needs a
   ~5 min deallocate: `az vm deallocate`, `az disk update --sku StandardSSD_LRS`, `az vm start`). Delete the Sentinel
   workspace + solution (and the key vault if unused).
3. When Hermes starts: resize to **B2als_v2** (4 GB, ~$33/month total): `az vm resize -g meow-meow_group -n dresrosa
   --size Standard_B2als_v2` (restarts the VM, IP stays). $100 then covers about 3 months.
4. Before the credit or the student status ends: either upgrade the subscription to pay-as-you-go (same setup, ~$20–33
   a month), or move to a free/cheaper host. If moving, the new server needs a static IP and that IP must be updated on
   the ICICI developer portal (ICICI and SEBI's 2026 rules tie API orders to the registered static IP).

### Where to go after the Azure credit (prices seen 12 Dec 2026; promo prices renew higher, Indian hosts add 18% GST)

| Host | Where | Plan | Price | Notes |
|---|---|---|---|---|
| Azure pay-as-you-go | Central India | same VM | ~$17.5/mo (~$31 with 4 GB) | zero migration, IP stays |
| AWS Lightsail | Mumbai | 4 GB bundle | $24/mo listed (global table) | static IP free while attached; Mumbai has lower transfer allowance |
| Hostinger KVM 1 | Mumbai | 1 vCPU / 4 GB | ₹599/mo promo, ~₹999 renewal | long prepaid terms; confirm dedicated IPv4 and outbound SMTP 587 |
| MilesWeb / Host IT Smart / RapidServer | India | 1–2 vCPU / 4 GB | ₹299–₹600/mo promo | small providers; check IPv4, support, renewal |
| Hetzner Cloud | Singapore | 2 vCPU / 4 GB | ~€5–8 (raised twice in 2026) | 1 TB traffic in Singapore; not in India but latency is fine |
| Oracle Always Free | Mumbai/Hyderabad | ARM | free | allowance reportedly cut in 2026; idle instances (CPU < 20%) get reclaimed. Chosen anyway (free); see the Oracle section below |

Any move: dedicated static IPv4 is a must (register it on the ICICI developer portal before switching), outbound
port 587 must be open (daily email via Gmail SMTP), Ubuntu 22.04/24.04. Migration = `vm_root.sh` + `deploy.sh` on the
new box, `pg_restore` the latest dump, point DuckDNS at the new IP, update ICICI's IP, then delete the Azure resources.

## Oracle Cloud Always Free (chosen 12 Dec 2026, server not created yet)

The user moved to Oracle's free tier instead of paying after the Azure credit. Facts checked against the account and
Oracle's Free Tier page on 12 Dec 2026:

- Home region **Hyderabad** (`ap-hyderabad-1`), one availability domain (`YINk:AP-HYDERABAD-1-AD-1`). Always Free
  compute exists only in the home region, so switching regions is not an option.
- Always Free Arm limit is **2 OCPUs / 12 GB in total** across all A1 instances. Going over disables and then deletes
  *all* A1 instances. The trial's own limits (41 cores, 277 GB) and $300 / 30-day credit are not the free allowance;
  anything paid made with trial credit is reclaimed. 200 GB block storage is free (the console's boot-volume price
  ignores it).
- Built so far (all free): VCN `stocklens-vcn` 10.0.0.0/16, internet gateway, default route 0.0.0.0/0, security list
  ingress TCP 22/80/443 + ICMP 3/4, public subnet `stocklens-public` 10.0.0.0/24.
- The A1 server: Ubuntu 26.04 aarch64, `VM.Standard.A1.Flex`, shielded instance off (it blocks a later resize), no
  ephemeral IP. Hyderabad keeps answering "Out of host capacity" (`InternalError`, sometimes 429 `TooManyRequests`), so a
  retry loop alternates 2/12 and 1/6 every 2 minutes. A 1/6 server can grow to 2/12 later.
- After launch: create a reserved public IP on the instance's private IP (`oci network public-ip create --lifetime
  RESERVED`); it survives instance deletion and is what goes on the ICICI developer portal.
- CLI: OCI CLI 3.98 at `~/bin/oci`, `oci session authenticate --region ap-hyderabad-1 --profile-name DEFAULT` (browser,
  user does it), then `--auth security_token`. Sessions last 1 hour; `oci session refresh` extends them only while still
  valid (up to 24 h), so refresh every 15 minutes.
- Before running `deploy/vm_root.sh` there: Oracle's Ubuntu images ship iptables rules that drop everything but 22, which
  ufw does not replace by itself; the script was written for 22.04 and the system Python on 26.04 is newer (use `uv` for
  3.12 if needed). Oracle may reclaim idle Always Free instances (CPU under 20% for 7 days); the live-price timers and
  Hermes keep it busy, but check.
- Migration order once the server is up (each step needs the user's go): `vm_root.sh` adapted, `deploy.sh`, `pg_restore`
  the latest dump, DuckDNS to the reserved IP, ICICI static IP, then Hermes on the server, then delete Azure.
