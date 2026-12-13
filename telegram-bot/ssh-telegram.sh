#!/bin/bash
# SSH login/logout alerts to Telegram.
# Called by PAM (pam_exec) on every SSH session open and close.
# Reuses the command bot's secrets: /etc/ssh-telegram.conf (BOT_TOKEN, CHAT_ID).

source /etc/ssh-telegram.conf

HOST=$(hostname)
TIME=$(date '+%d/%m/%Y %H:%M:%S')
USER_NAME="${PAM_USER:-unknown}"
FROM="${PAM_RHOST:-unknown}"

case "$PAM_TYPE" in
  open_session)
    MSG="🔐 SSH LOGIN on ${HOST}
👤 User: ${USER_NAME}
🌍 From: ${FROM}
🕒 ${TIME}"
    ;;
  close_session)
    MSG="🚪 SSH LOGOUT on ${HOST}
👤 User: ${USER_NAME}
🌍 From: ${FROM}
🕒 ${TIME}"
    ;;
  *)
    exit 0
    ;;
esac

# Fire-and-forget (&) so a slow network never delays the SSH session.
curl -s --max-time 10 -X POST "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" \
  -d chat_id="${CHAT_ID}" \
  --data-urlencode text="${MSG}" > /dev/null 2>&1 &

exit 0
