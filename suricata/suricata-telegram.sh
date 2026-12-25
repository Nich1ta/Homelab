#!/bin/bash
# Forward new Suricata fast.log alerts to Telegram.
# Reuses the Telegram bot's secrets in /etc/ssh-telegram.conf (BOT_TOKEN, CHAT_ID).
#
# Install:
#   sudo cp suricata-telegram.sh /usr/local/bin/
#   sudo chmod 700 /usr/local/bin/suricata-telegram.sh
#   sudo cp suricata-telegram.service /etc/systemd/system/
#   sudo systemctl enable --now suricata-telegram

source /etc/ssh-telegram.conf

LOG=/var/log/suricata/fast.log
API="https://api.telegram.org/bot${BOT_TOKEN}/sendMessage"

# Simple throttle so a scan can't flood your phone:
# at most MAX alerts per WINDOW seconds, then mute until the window resets.
MAX=15
WINDOW=60
count=0
window_start=$(date +%s)

send() {
  curl -s --max-time 10 -X POST "$API" \
    -d chat_id="${CHAT_ID}" --data-urlencode text="$1" >/dev/null 2>&1
}

# -n0: only new lines (don't replay old alerts on restart)
# -F : keep following across log rotation
tail -n0 -F "$LOG" | while read -r line; do
  [ -z "$line" ] && continue

  now=$(date +%s)
  if [ $((now - window_start)) -ge $WINDOW ]; then
    window_start=$now
    count=0
  fi
  count=$((count + 1))

  if [ $count -gt $MAX ]; then
    # send the "muting" notice once per window, then stay quiet
    [ $count -eq $((MAX + 1)) ] && send "⚠️ Suricata: lots of alerts right now, muting for the rest of this minute…"
    continue
  fi

  send "🚨 Suricata alert on $(hostname):
${line}"
done
