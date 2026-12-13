# AdGuard Home

## What it does
AdGuard Home runs on the Pi as the DNS server for my network. Every device asks the Pi to resolve domain names, and requests to ad, tracking and known malicious domains are blocked before a connection is even made.

## Why AdGuard Home
- Works for **every device on the network** (TV, consoles, phones) without installing anything on them
- Supports **encrypted upstream DNS** (DNS-over-HTTPS / DNS-over-TLS), so my ISP can't read my DNS queries
- Clean web UI with per-client query logs, which is useful to see what devices are actually contacting

<!-- Optional: one line on why not Pi-hole, if you considered it -->

## Setup
<!-- TODO: fill in how you installed it -->
- Installation method: <!-- native install script / Docker -->
- Web UI port: <!-- e.g. 3000 or 80 -->
- How devices use it: <!-- router DHCP points DNS to the Pi / set manually on each device -->
- Upstream DNS: <!-- e.g. https://dns.quad9.net/dns-query -->
- Blocklists: <!-- e.g. AdGuard DNS filter, OISD, ... -->

## Results
<!-- TODO: open the AdGuard dashboard and add real numbers, plus a screenshot (blur client names/IPs) -->
- Queries per day: ~
- Blocked: ~ %

![AdGuard dashboard](../docs/adguard-dashboard.png)

## Security notes
- The admin UI is only reachable from the LAN and Tailscale, never from the internet
- Admin account uses a strong, unique password
