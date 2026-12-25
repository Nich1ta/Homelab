# 🏠 Raspberry Pi Homelab

A personal homelab built on a Raspberry Pi 5, used to learn self-hosting, networking and security hands-on.
I'm a Computer Engineering student (Ingegneria delle tecnologie informatiche, Università di Parma) aiming for a career in cybersecurity. This repo documents what I built, **why I made each choice**, and what broke along the way.

> Set up in autumn 2026 and documented here afterwards. Configs are sanitized: no keys, passwords or real IPs.

---

## Hardware

| Component | Details |
|---|---|
| Board | Raspberry Pi 5 (8 GB) |
| Power | Official Raspberry Pi 27W USB-C PSU |
| Network | Wired to the home router via Gigabit Ethernet |
| Storage | Predator GM7 1 TB NVMe SSD in an actively cooled USB enclosure |
| OS | Raspberry Pi OS (64-bit, Debian 13 "Trixie") |

## Architecture

```mermaid
flowchart LR
    subgraph Home LAN
        Router[Home router]
        Pi[Raspberry Pi 5]
        SSD[(1 TB SSD<br/>ext4)]
        Mac[MacBook]
        Devices[Other devices]
    end
    Remote[Mac / phone<br/>outside home]

    Router --- Pi
    Pi --- SSD
    Mac -- DNS queries --> Pi
    Devices -- DNS queries --> Pi
    Mac -- SMB share --> Pi
    Remote -- Tailscale<br/>WireGuard tunnel --> Pi
    Phone[My phone<br/>Telegram] -. bot commands via Telegram .-> Pi
```

## Services

| Service | Purpose | Docs |
|---|---|---|
| **AdGuard Home** | Network-wide DNS filtering (ads, trackers, malware domains) | [adguard/](adguard/) |
| **Tailscale** | Secure remote access without opening any port on the router | [tailscale/](tailscale/) |
| **Samba NAS** | Always-on 1 TB network storage, reachable at home and remotely | [nas-ssd/](nas-ssd/) |
| **Telegram bot** | Monitor and control the Pi from my phone: health, network scan with unknown-device alerts, device investigation | [telegram-bot/](telegram-bot/) |
| **Suricata IDS** | Intrusion detection on the wired interface, with real-time alerts pushed to Telegram | [suricata/](suricata/) |

## Security approach

The guiding rule: **nothing on the Pi is exposed to the public internet.** All remote access goes through Tailscale (WireGuard), so the router has zero port forwards.

- [x] No port forwarding on the router
- [x] SSH with key authentication only (password login disabled)
- [x] Default `pi` user not used (login is a non-default user)
- [ ] Automatic security updates (`unattended-upgrades`)
- [ ] Firewall (`ufw`) allowing only needed ports on LAN + Tailscale interface
- [ ] Samba share restricted to authenticated users
- [ ] Tailscale ACLs limiting which devices can reach the Pi

## Lessons learned

Problems I hit and how I solved them → [lessons-learned.md](lessons-learned.md)

## Next steps

- Monitoring dashboard (Uptime Kuma or Grafana + Prometheus)
- Automated backups of the SSD
- Fail2ban + log review
- An isolated vulnerable lab (e.g. DVWA in Docker) for practicing web security
- Give the Suricata IDS full-LAN visibility (managed switch with port mirroring, or OpenWrt inline)
