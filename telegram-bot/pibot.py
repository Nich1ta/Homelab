#!/usr/bin/env python3
# Raspberry Pi Telegram command bot — answers only the CHAT_ID in the config.
import json, shutil, subprocess, threading, time, ipaddress
import urllib.request, urllib.parse

# ---------- config ----------
conf = {}
with open("/etc/ssh-telegram.conf") as f:
    for line in f:
        if "=" in line:
            k, v = line.strip().split("=", 1)
            conf[k] = v.strip('"')
TOKEN, CHAT_ID = conf["BOT_TOKEN"], int(conf["CHAT_ID"])
API   = "https://api.telegram.org/bot" + TOKEN + "/"
LED   = "/sys/class/leds/ACT/trigger"
DEVICES_FILE = "/etc/pibot-devices.conf"
SUBNET = "192.168.1.0/24"          # change to your home subnet

# ---------- helpers ----------
def api(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(API + method, data=data, timeout=70) as r:
        return json.load(r)

def send(text):
    try: api("sendMessage", chat_id=CHAT_ID, text=text[:4000])
    except Exception: pass

def sh(cmd, timeout=60):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return (r.stdout or r.stderr).strip()

def load_known():
    known = {}
    try:
        for line in open(DEVICES_FILE):
            if "=" in line and not line.strip().startswith("#"):
                mac, name = line.split("=", 1)
                known[mac.strip().upper()] = name.strip()
    except FileNotFoundError: pass
    return known

# ---------- commands ----------
def cmd_help(_):
    return ("🤖 Pi commands:\n"
            "/status - health of the Pi\n"
            "/devices - who's on the home network\n"
            "/whois IP - identify a device\n"
            "/ip - public IP of home\n"
            "/logins - last logins\n"
            "/blink - flash the LED\n"
            "/cancel - kill switch (restart the bot)\n"
            "/reboot confirm - restart the Pi")

def cmd_status(_):
    temp   = sh("vcgencmd measure_temp").replace("temp=", "")
    uptime = sh("uptime -p")
    load   = " ".join(open("/proc/loadavg").read().split()[:3])
    mem = {}
    for line in open("/proc/meminfo"):
        k, v = line.split(":"); mem[k] = int(v.split()[0])
    ram_used  = (mem["MemTotal"] - mem["MemAvailable"]) / 1048576
    ram_total = mem["MemTotal"] / 1048576
    d = shutil.disk_usage("/")
    return ("📊 Pi status\n"
            "🌡 Temp: " + temp + "\n"
            "⏱ " + uptime + "\n"
            "⚙️ Load: " + load + "\n"
            "🧠 RAM: %.1f / %.1f GB\n" % (ram_used, ram_total) +
            "💾 Disk: %.1f / %.1f GB (%d%%)" % (d.used/1e9, d.total/1e9, d.used*100/d.total))

def cmd_devices(_):
    send("🔍 Scanning network...")
    out = sh("nmap -sn -n -T4 --max-retries 1 " + SUBNET, timeout=120)
    known, hosts = load_known(), []
    for line in out.splitlines():
        if line.startswith("Nmap scan report for"):
            hosts.append({"ip": line.split()[-1], "mac": None, "vendor": ""})
        elif line.startswith("MAC Address:") and hosts:
            parts = line.split(" ", 3)
            hosts[-1]["mac"]    = parts[2].upper()
            hosts[-1]["vendor"] = parts[3].strip("()") if len(parts) > 3 else ""
    result, unknown = [], 0
    for h in hosts:
        if h["mac"] is None:
            result.append("🍓 This Pi - " + h["ip"])
        elif h["mac"] in known:
            result.append("✅ " + known[h["mac"]] + " - " + h["ip"])
        else:
            unknown += 1
            result.append("❓ Unknown - " + h["ip"] + "\n      " + h["mac"] + " (" + h["vendor"] + ")")
    msg = "📡 %d devices online:\n" % len(hosts) + "\n".join(result)
    if unknown: msg += "\n\n⚠️ %d unknown device(s)" % unknown
    return msg

def cmd_whois(text):
    parts = text.split()
    if len(parts) != 2:
        return "Usage: /whois 192.168.1.20"
    try:
        ip = ipaddress.ip_address(parts[1])
    except ValueError:
        return "❌ That's not a valid IP address."
    if ip not in ipaddress.ip_network(SUBNET):
        return "❌ Only devices on the home network."
    ip = str(ip)
    send("🕵️ Investigating " + ip + "... (~1 minute)")
    r = subprocess.run(["nmap", "-O", "-sV", "--top-ports", "100", "-T4",
                        "--dns-servers", "192.168.1.1", ip],
                       capture_output=True, text=True, timeout=240)
    keep = ("Nmap scan report", "MAC Address", "Device type",
            "Running", "OS details", "Service Info")
    found = [l for l in r.stdout.splitlines()
             if l.startswith(keep) or ("/tcp" in l and "open" in l)]
    return "🕵️ Report for " + ip + ":\n" + "\n".join(found) if found else "🤷 No answer from " + ip

def cmd_ip(_):
    with urllib.request.urlopen("https://api.ipify.org", timeout=10) as r:
        return "🌍 Public IP: " + r.read().decode()

def cmd_logins(_):
    return "🔐 Last logins:\n" + sh("last -n 5 -a | head -n 5")

def cmd_blink(_):
    current = open(LED).read()
    old = current[current.index("[") + 1 : current.index("]")]
    open(LED, "w").write("heartbeat")
    threading.Timer(10, lambda: open(LED, "w").write(old)).start()
    return "💚 Look at the Pi — the green LED is blinking for 10 seconds!"

def cmd_cancel(_):
    send("🛑 Kill switch: stopping everything and restarting...")
    subprocess.Popen(["sh", "-c", "sleep 2; systemctl restart pibot"])
    return None

def cmd_reboot(text):
    if "confirm" not in text:
        return "⚠️ Send '/reboot confirm' to really reboot."
    send("🔄 Rebooting... back in about a minute.")
    subprocess.Popen(["sh", "-c", "sleep 2; reboot"])
    return None

COMMANDS = {"/start": cmd_help, "/help": cmd_help, "/status": cmd_status,
            "/devices": cmd_devices, "/whois": cmd_whois, "/ip": cmd_ip,
            "/logins": cmd_logins, "/blink": cmd_blink, "/cancel": cmd_cancel,
            "/reboot": cmd_reboot}

# ---------- each command runs in its own thread ----------
def run(handler, text):
    try:
        reply = handler(text) if handler else "❓ Unknown command. Try /help"
    except Exception as e:
        reply = "⚠️ Error: " + str(e)
    if reply: send(reply)

# ---------- main loop ----------
send("🤖 Pi bot online. Send /help")
offset = None
try:                                   # skip messages queued while offline
    pending = api("getUpdates", timeout=0)["result"]
    if pending: offset = pending[-1]["update_id"] + 1
except Exception: pass

while True:
    try:
        params = {"timeout": 60}
        if offset: params["offset"] = offset
        updates = api("getUpdates", **params)["result"]
    except Exception:
        time.sleep(5); continue
    for u in updates:
        offset = u["update_id"] + 1
        msg = u.get("message") or {}
        if msg.get("chat", {}).get("id") != CHAT_ID:
            continue                    # ignore everyone except you
        text = (msg.get("text") or "").strip()
        cmd  = text.split()[0].split("@")[0].lower() if text else ""
        threading.Thread(target=run, args=(COMMANDS.get(cmd), text), daemon=True).start()
