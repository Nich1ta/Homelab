# Lessons learned

Problems I actually hit while building this, and how I fixed them. Every bug is good material.

## Suricata was flagging my own Telegram bot

**Problem:** Right after getting Suricata running, the alert log filled with "Observed Telegram API Domain" alerts, and once I wired alerts to Telegram I got a burst of notifications from a single test.

**Cause:** The Emerging Threats ruleset flags connections to `api.telegram.org`, because malware often abuses Telegram for command-and-control. Here that traffic was just my own monitoring bot — a textbook false positive. Left in place it would also have caused a feedback loop: the alert forwarder talks to Telegram, which trips the rule, which sends another alert, and so on.

**Fix:** Suppressed those rules with a `re:Telegram` line in `/etc/suricata/disable.conf`, then re-ran `suricata-update` and restarted the service. A cleaner refinement for later is to suppress only traffic coming *from the Pi's own IP*, so the same activity from another host would still be detected.

## A single ping set off a flood of alerts

**Problem:** My custom ICMP test rule fired once per packet, so a normal `ping` produced dozens of identical alerts (and Telegram messages).

**Cause:** By default every packet that matches a rule is its own alert — there's no rate limiting.

**Fix:** Added `threshold: type limit, track by_src, count 1, seconds 60` to the rule, which collapses repeated matches from one source into a single alert per minute. The forwarder script also has its own throttle as a backstop.
