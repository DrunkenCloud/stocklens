#!/usr/bin/env bash
set -euo pipefail

echo "==> Postgres: fewer connection slots"
sudo tee /etc/postgresql/14/main/conf.d/stocklens.conf >/dev/null <<PG
max_connections = 30
PG
sudo systemctl restart postgresql

echo "==> Journal capped at 200 MB"
sudo mkdir -p /etc/systemd/journald.conf.d
sudo tee /etc/systemd/journald.conf.d/size.conf >/dev/null <<JD
[Journal]
SystemMaxUse=200M
JD
sudo systemctl restart systemd-journald
sudo journalctl --vacuum-size=200M

echo "==> Unused services"
if command -v snap >/dev/null 2>&1; then
  sudo snap remove --purge lxd 2>/dev/null || true
  sudo apt-get -y purge snapd
  sudo rm -rf /snap /var/snap /var/lib/snapd
fi
sudo systemctl disable --now multipathd.service multipathd.socket 2>/dev/null || true
sudo systemctl mask packagekit.service 2>/dev/null || true
sudo systemctl stop packagekit.service 2>/dev/null || true
sudo apt-get -y autoremove

echo "==> Swap to 2 GB"
if [ "$(stat -c %s /swapfile)" -lt 2000000000 ]; then
  sudo fallocate -l 1G /swapfile.tmp
  sudo chmod 600 /swapfile.tmp
  sudo mkswap /swapfile.tmp >/dev/null
  sudo swapon /swapfile.tmp
  sudo swapoff /swapfile
  sudo fallocate -l 2G /swapfile
  sudo mkswap /swapfile >/dev/null
  sudo swapon /swapfile
  sudo swapoff /swapfile.tmp
  sudo rm /swapfile.tmp
fi

echo
free -h
systemctl --failed --no-legend
echo "Done."
