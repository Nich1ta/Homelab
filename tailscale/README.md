# Tailscale: remote access

## What it does
Tailscale creates a private, encrypted mesh network (built on **WireGuard**) between my devices. From anywhere I can reach the Pi (SSH, AdGuard UI, the NAS) as if I were at home.

## Why Tailscale instead of port forwarding
Opening ports on the router (e.g. SSH on 22 or SMB on 445) would expose the Pi to constant internet-wide scanning and brute-force attempts. SMB in particular should **never** be exposed publicly.
With Tailscale:
- **Zero open ports** on the router: connections are outbound-only and NAT traversal is handled automatically
- Every device is **authenticated** with my identity provider before joining
- Traffic is end-to-end encrypted with WireGuard

## Alternatives I tried
- **Twingate**: also a zero-trust remote access tool. <!-- TODO: one line on why you chose Tailscale over it, e.g. simpler setup, direct device-to-device connections, free tier fitted better -->
- **Port forwarding / plain VPN server**: rejected for the attack-surface reasons above

## Setup
```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```
<!-- TODO: add anything else you configured, e.g. MagicDNS, `--accept-dns=false`, key expiry disabled for the Pi, ACLs -->

## Security notes
- Key expiry: <!-- enabled / disabled for the Pi, and why -->
- ACLs: <!-- default allow-all between my devices / restricted -->
- Devices on the tailnet: <!-- e.g. Pi, MacBook, phone -->
