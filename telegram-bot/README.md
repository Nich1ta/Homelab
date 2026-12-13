# 🤖 Pi Telegram bot

A self-hosted Telegram bot that lets me **monitor and control the Raspberry Pi from my phone, from anywhere**, without opening any port on my router.

## Commands

| Command | What it does |
|---|---|
| `/status` | Temperature, uptime, load, RAM and disk usage |
| `/devices` | Scans the home network with `nmap` and lists who's online. Known devices get a name, **unknown devices are flagged** |
| `/whois <IP>` | Investigates one device: open ports, running services, OS fingerprint |
| `/ip` | Public IP of the home connection |
| `/logins` | Last 5 logins to the Pi |
| `/blink` | Flashes the Pi's green LED for 10 s (handy to find which board is which) |
| `/cancel` | Kill switch: restarts the bot, stopping any running scan |
| `/reboot confirm` | Reboots the Pi (requires the word `confirm`) |

<!-- TODO: add a screenshot of a /devices or /status reply from your phone (blur IPs and MACs) -->

## How it works

```mermaid
flowchart LR
    Phone[My phone<br/>Telegram] -- command --> TG[Telegram servers]
    Pi[pibot.py on the Pi] -- long polling<br/>outbound HTTPS --> TG
    Pi -- nmap --> LAN[Home network]
```

- **Long polling, no webhook:** the Pi *asks* Telegram for new messages over outbound HTTPS. Nothing has to be reachable from the internet, so **no port forwarding** is needed.
- **Each command runs in its own thread**, so a slow network scan never blocks other commands like `/status`.
- **Runs 24/7 as a systemd service** with automatic restart on crash ([pibot.service](pibot.service)).
- Uses only the Python standard library (`urllib`, `subprocess`, `threading`), no third-party Telegram library.

## Security design

Building a bot that can scan networks and reboot a machine means thinking about who can use it:

- **Single-user only:** the bot ignores every message whose chat ID isn't mine (`CHAT_ID` in the config).
- **Secrets out of the code:** the token and chat ID live in `/etc/ssh-telegram.conf` with `chmod 600`, never in the script or this repo.
- **Input validation on `/whois`:** the argument must parse as a real IP address *and* be inside the home subnet, so the bot can't be used to scan the internet or inject shell commands.
- **Destructive actions need confirmation:** `/reboot` does nothing without `confirm`.
- **Stale commands are skipped:** on startup the bot discards messages queued while it was offline, so an old `/reboot` can't fire unexpectedly.
- **Kill switch:** `/cancel` restarts the service if something hangs.

### Known limitations / next steps
- The service currently runs as **root**, because `nmap -O` (OS detection) needs raw sockets. Next step: a dedicated user with only the needed capabilities (`CAP_NET_RAW`, `CAP_NET_ADMIN`) and systemd hardening (`NoNewPrivileges`, `ProtectSystem`).
- `/devices` and `/whois` only scan **my own network**. Scanning networks you don't own is illegal in many countries.

## Setup

```bash
sudo apt install -y nmap

# secrets
sudo cp ssh-telegram.conf.example /etc/ssh-telegram.conf
sudo nano /etc/ssh-telegram.conf          # paste token + chat id
sudo chmod 600 /etc/ssh-telegram.conf

# optional: names for known devices
sudo cp pibot-devices.conf.example /etc/pibot-devices.conf

# the bot
sudo cp pibot.py /usr/local/bin/pibot.py
sudo chmod 700 /usr/local/bin/pibot.py
# edit SUBNET at the top of pibot.py to match your network

# run 24/7
sudo cp pibot.service /etc/systemd/system/
sudo systemctl enable --now pibot
systemctl status pibot                    # should be: active (running)
```

Get the bot token from **@BotFather** (`/newbot`). To find your chat ID, message the bot once, then open `https://api.telegram.org/bot<TOKEN>/getUpdates`. Optionally send `/setcommands` to BotFather to get the tap-to-run command menu.
