#!/usr/bin/env python3
"""
cat_status.py — read-only homelab status server for the ESP32 "Root" cat display.

Exposes GET /status as JSON over the LAN. The ESP32 (JC2432W328C) polls it every
few seconds and decides the cat's mood from the numbers. This service never
changes anything on the Pi — it only reads and reports.

Standard library only, no pip installs.
Runs as a systemd service (see cat-status.service).

Config lives in /etc/cat-status.conf (see cat-status.conf.example).
Device names are reused from the Telegram bot's /etc/pibot-devices.conf.
"""

import json
import os
import shutil
import subprocess
import time
import urllib.request
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ---------- config (overridable from /etc/cat-status.conf) ----------
CONF = {
    "PORT": "8080",
    "TOKEN": "",                       # if set, caller must pass ?token=...
    "SSD_MOUNT": "/mnt/ssd",           # your NAS SSD mount point
    "DEVICES_FILE": "/etc/pibot-devices.conf",
    "WEATHER_LAT": "44.80",            # Parma
    "WEATHER_LON": "10.33",
    "HOT_THRESHOLD": "75",             # °C -> "too hot" mood
    "SSH_WINDOW_MIN": "10",            # count an SSH login as "recent" for N min
}


def load_conf(path="/etc/cat-status.conf"):
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            CONF[key.strip()] = val.strip().strip('"').strip("'")


# ---------- individual readings (all best-effort, never raise) ----------
def cpu_temp():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return round(int(f.read().strip()) / 1000, 1)
    except Exception:
        return None


def mem():
    try:
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                info[k] = int(v.strip().split()[0])  # kB
        total = info["MemTotal"]
        avail = info.get("MemAvailable", info["MemFree"])
        used = total - avail
        return {"used_pct": round(used * 100 / total), "total_mb": round(total / 1024)}
    except Exception:
        return None


def disk(path):
    try:
        u = shutil.disk_usage(path)
        return {"used_pct": round(u.used * 100 / u.total), "total_gb": round(u.total / 1e9)}
    except Exception:
        return None


def uptime():
    try:
        with open("/proc/uptime") as f:
            secs = int(float(f.read().split()[0]))
        d, rem = divmod(secs, 86400)
        h, rem = divmod(rem, 3600)
        m = rem // 60
        return f"{d}d {h}h {m}m" if d else f"{h}h {m}m"
    except Exception:
        return None


def known_devices():
    """MAC(lower) -> name, read from the Telegram bot's device list."""
    names = {}
    path = CONF["DEVICES_FILE"]
    if not os.path.exists(path):
        return names
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.replace("=", " ").split(None, 1)
                if len(parts) == 2:
                    names[parts[0].lower()] = parts[1]
    except Exception:
        pass
    return names


def devices():
    """Passive read of the kernel neighbour (ARP) table — no active scan."""
    try:
        out = subprocess.run(["ip", "neigh"], capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return None
    names = known_devices()
    found = {}  # mac -> {ip, name}, deduped across interfaces/states
    for line in out.splitlines():
        if "lladdr" not in line:
            continue
        parts = line.split()
        ip = parts[0]
        iface = parts[parts.index("dev") + 1] if "dev" in parts else ""
        # skip Docker's internal bridge/veth neighbours — containers, not LAN devices
        if iface == "docker0" or iface.startswith(("veth", "br-")):
            continue
        mac = parts[parts.index("lladdr") + 1].lower()
        state = parts[-1]
        if state in ("FAILED", "INCOMPLETE"):
            continue
        if mac not in found:
            found[mac] = {"ip": ip, "name": names.get(mac) or "unknown"}
    seen = [{"mac": m, "ip": v["ip"], "name": v["name"]} for m, v in found.items()]
    unknown = sum(1 for d in seen if d["name"] == "unknown")
    return {"count": len(seen), "unknown": unknown, "list": seen}


def ssh_recent():
    """Was there an accepted SSH login in the last SSH_WINDOW_MIN minutes?"""
    mins = CONF["SSH_WINDOW_MIN"]
    try:
        out = subprocess.run(
            ["journalctl", "_COMM=sshd", "--since", f"-{mins} min", "-o", "cat", "--no-pager"],
            capture_output=True, text=True, timeout=5,
        ).stdout
        return any("Accepted" in l for l in out.splitlines())
    except Exception:
        return False


_weather_cache = {"ts": 0, "data": None}


def weather():
    if time.time() - _weather_cache["ts"] < 900 and _weather_cache["data"]:
        return _weather_cache["data"]
    try:
        q = urllib.parse.urlencode({
            "latitude": CONF["WEATHER_LAT"], "longitude": CONF["WEATHER_LON"],
            "current": "temperature_2m,weather_code", "timezone": "Europe/Rome",
        })
        with urllib.request.urlopen("https://api.open-meteo.com/v1/forecast?" + q, timeout=6) as r:
            cur = json.load(r)["current"]
        data = {"temp": round(cur["temperature_2m"]), "cond": _wcode(cur["weather_code"])}
        _weather_cache.update(ts=time.time(), data=data)
        return data
    except Exception:
        return _weather_cache["data"]


def _wcode(code):
    if code == 0:
        return "clear"
    if code in (1, 2, 3):
        return "cloudy"
    if code in (45, 48):
        return "fog"
    if 51 <= code <= 67 or 80 <= code <= 82:
        return "rain"
    if 71 <= code <= 77 or 85 <= code <= 86:
        return "snow"
    if code >= 95:
        return "storm"
    return "cloudy"


def suggested_mood(temp, ssh):
    """Convenience hint. The board may override (e.g. 'asleep' at night).

    'unknown_device' is intentionally NOT driven by the ARP snapshot: on a real
    network there are always some un-named devices (router, phones with MAC
    randomisation, etc.), so it would be stuck on. A proper 'a new device just
    joined' signal is a separate future feature.
    """
    if temp is not None and temp >= float(CONF["HOT_THRESHOLD"]):
        return "too_hot"
    if ssh:
        return "ssh"
    return "calm"


def build_status():
    t = cpu_temp()
    dev = devices() or {}
    ssh = ssh_recent()
    return {
        "name": "Root",
        "cpu_temp": t,
        "ram": mem(),
        "disk_root": disk("/"),
        "disk_ssd": disk(CONF["SSD_MOUNT"]),
        "uptime": uptime(),
        "devices": dev,
        "ssh_login_recent": ssh,
        "weather": weather(),
        "suggested_mood": suggested_mood(t, ssh),
        "ts": int(time.time()),
    }


# ---------- HTTP ----------
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/status":
            self.send_response(404)
            self.end_headers()
            return
        if CONF["TOKEN"]:
            qs = urllib.parse.parse_qs(parsed.query)
            if qs.get("token", [""])[0] != CONF["TOKEN"]:
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b'{"error":"forbidden"}')
                return
        body = json.dumps(build_status()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # quiet


def main():
    load_conf()
    port = int(CONF["PORT"])
    print(f"cat_status serving on :{port}/status")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
