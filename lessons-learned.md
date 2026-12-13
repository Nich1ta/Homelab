# Lessons learned

Things that broke or didn't work, and what I learned from them.

---

## 1. DNS failing on the MacBook over a phone hotspot
**Problem:** <!-- TODO: describe what happened, e.g. websites wouldn't load on the Mac when tethered to the phone while Tailscale was on -->

**Cause:** <!-- TODO: e.g. Tailscale's DNS settings pointed the Mac to AdGuard on the Pi, which wasn't reachable / conflicted with the hotspot's DNS -->

**Fix:** <!-- TODO: what you changed -->

**Takeaway:** DNS is a single point of failure. When you make one machine the DNS server for everything, you have to think about what happens when it's unreachable.

---

<!-- Add more as they happen: every problem you debug is good material -->
