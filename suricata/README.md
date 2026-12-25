# Suricata IDS

Network intrusion detection on the Raspberry Pi 5, watching the wired interface and pushing alerts straight to Telegram. It reuses the credentials from the Telegram command bot, so there's a single place for secrets.

## Overview

- **Engine:** Suricata 7.0 in IDS mode on `eth0`
- **Rules:** Emerging Threats Open ruleset (~53k rules enabled) via `suricata-update`, plus one custom local rule
- **Alerts:** a small service tails `fast.log` and forwards new alerts to Telegram in real time

## Scope (and a known limitation)

The Pi sits on a switched LAN, so Suricata currently sees traffic **to and from the Pi itself** (plus broadcast/multicast), not the whole network. That's enough to catch anything aimed at the Pi and to learn the tooling. Full-LAN visibility needs either a managed switch with port mirroring (SPAN) or the router running the IDS inline (OpenWrt) — on the roadmap.

## Install

```bash
sudo apt install -y suricata
```

Point it at the wired NIC — in `/etc/default/suricata`:
```
IFACE=eth0
```

Set the local network in `/etc/suricata/suricata.yaml`:
```yaml
vars:
  address-groups:
    HOME_NET: "[192.168.1.0/24]"
```

Pull the ruleset and add the custom rule file:
```bash
sudo suricata-update
sudo cp local.rules.example /var/lib/suricata/rules/local.rules
```
Then add `local.rules` to the `rule-files:` list in `suricata.yaml`:
```yaml
rule-files:
  - suricata.rules
  - local.rules
```

Validate and start:
```bash
sudo suricata -T -c /etc/suricata/suricata.yaml -v   # expect "successfully loaded"
sudo systemctl enable --now suricata
```

## Tuning

Two changes turned a noisy default install into something usable:

- **Suppressed the Telegram rules.** The ET ruleset flags connections to `api.telegram.org` (malware often abuses Telegram for command-and-control), but here that traffic is just the homelab's own bot — a textbook false positive. Disabled with a line in `/etc/suricata/disable.conf`:
  ```
  re:Telegram
  ```
  followed by `sudo suricata-update && sudo systemctl restart suricata`. This also prevents a feedback loop: the alert forwarder itself talks to Telegram, which would otherwise trip the rule endlessly.

- **Rate-limited the test rule.** The custom ICMP rule fired once per packet, so a ping flood meant dozens of alerts. A `threshold` collapses that to one alert per source per minute (see `local.rules.example`).

## Telegram alerts

- `suricata-telegram.sh` — tails `/var/log/suricata/fast.log`, forwards each new alert to Telegram, reuses `/etc/ssh-telegram.conf` (`BOT_TOKEN`, `CHAT_ID`), and throttles to 15 alerts/minute so a scan can't spam the phone.
- `suricata-telegram.service` — runs it as a systemd service.

```bash
sudo cp suricata-telegram.sh /usr/local/bin/
sudo chmod 700 /usr/local/bin/suricata-telegram.sh
sudo cp suricata-telegram.service /etc/systemd/system/
sudo systemctl enable --now suricata-telegram
```

## Testing

- **Real ET signature**, from the Pi: `curl http://testmynids.org/uid/index.html` → triggers *GPL ATTACK_RESPONSE id check returned root*.
- **Custom rule**, from another host (e.g. a Kali VM): `ping <pi-ip>` → triggers *LOCAL ping to homelab*.

Watch them live with `sudo tail -f /var/log/suricata/fast.log`.

## Files

| File | Purpose |
|------|---------|
| `suricata-telegram.sh` | Forwards `fast.log` alerts to Telegram |
| `suricata-telegram.service` | systemd unit for the forwarder |
| `local.rules.example` | Custom, rate-limited detection rule |
