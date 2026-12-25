# Cat display — Pi status feed

The Raspberry Pi half of a desk gadget: an ESP32 with a small screen showing a pixel cat ("Root") whose mood reflects the homelab's state. This is the **read-only data service** that runs on the Pi; the ESP32 polls it over Wi-Fi and draws the cat from the numbers.

> Hardware (ESP32 JC2432W328C) arriving Jan 2026 — the firmware lives in its own repo/section once the board is in hand. This Pi service is done and testable now.

## Endpoint

`GET /status` → JSON, served on port 8080. Example:

```json
{
  "name": "Root",
  "cpu_temp": 47.2,
  "ram": { "used_pct": 22, "total_mb": 8062 },
  "disk_root": { "used_pct": 4, "total_gb": 125 },
  "disk_ssd": { "used_pct": 0, "total_gb": 1007 },
  "uptime": "22d 10h 0m",
  "devices": { "count": 4, "unknown": 2, "list": [ { "mac": "...", "ip": "192.168.1.1", "name": "Router" } ] },
  "ssh_login_recent": false,
  "weather": { "temp": 4, "cond": "fog" },
  "suggested_mood": "calm",
  "ts": 1798220170
}
```

The board decides the cat's mood from `suggested_mood` (plus its own clock for an "asleep" state at night) and shows the stats.

## Design notes

- **No dependencies, no secrets.** Pure Python standard library; nothing to `pip install`, and the only config is the SSD mount path.
- **Read-only.** The service only reads system state — it never changes anything on the Pi. The systemd unit sandboxes it (`ProtectSystem=strict`, `ProtectHome`).
- **Passive device detection.** Devices come from the kernel ARP table (`ip neigh`), not an active scan, so polling stays cheap. It reflects devices the Pi has *recently* exchanged traffic with. Docker's internal bridge addresses are filtered out.
- **Device names** are read from `/etc/pibot-devices.conf` (`MAC=Name` per line) — the same file the Telegram bot uses, so there's one list to maintain.
- **Weather** comes from Open-Meteo (Parma); the board never calls the internet directly.
- **`suggested_mood`** is driven by temperature and recent SSH logins. It deliberately does *not* flag "unknown device" from the ARP snapshot (every network always has un-named devices — routers, phones with MAC randomisation); a proper "a new device just joined" signal is a planned addition.

## Run

```bash
# optional config — only needed if the SSD isn't at /mnt/ssd
sudo cp cat-status.conf.example /etc/cat-status.conf

# quick test
python3 cat_status.py          # then curl http://localhost:8080/status

# install as a service
sudo cp cat_status.py /usr/local/bin/
sudo cp cat-status.service /etc/systemd/system/
sudo systemctl enable --now cat-status
```

## Files

| File | Purpose |
|------|---------|
| `cat_status.py` | The status API |
| `cat-status.service` | systemd unit |
| `cat-status.conf.example` | Optional config (SSD mount, optional access token) |

## Roadmap

- [x] Pi status service
- [ ] ESP32 firmware (PlatformIO/C++) — fetch `/status`, draw Root (board pending)
- [ ] "New device joined" detection for the `unknown_device` mood
