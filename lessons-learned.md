# Lessons learned

Things that broke or didn't work, and what I learned from them.

---

## 1. DNS failing on the MacBook over a phone hotspot
**Problem:** <!-- TODO: describe what happened, e.g. websites wouldn't load on the Mac when tethered to the phone while Tailscale was on -->

**Cause:** <!-- TODO: e.g. Tailscale's DNS settings pointed the Mac to AdGuard on the Pi, which wasn't reachable / conflicted with the hotspot's DNS -->

**Fix:** <!-- TODO: what you changed -->

**Takeaway:** DNS is a single point of failure. When you make one machine the DNS server for everything, you have to think about what happens when it's unreachable.

---

## 2. Hosting a Valheim dedicated server on ARM (abandoned)
**Goal:** Host a Valheim dedicated server on the Pi so friends could join any time.

**What I did:** Valheim's server is x86-only, so I ran it on the Pi's ARM CPU using **box64** (an x86-64 → ARM64 translation layer).

**Problem:** The server ran, but **crossplay**, which a player on PS5 needed to join, could not work under emulation.

**Outcome:** I removed the server and kept the world in the game's cloud save instead.

**Takeaway:** CPU architecture matters. Emulation/translation layers can run a lot, but not everything, especially software with platform-specific networking or anti-cheat components. Check compatibility before committing to a design.

---

<!-- Add more as they happen: every problem you debug is good material -->
