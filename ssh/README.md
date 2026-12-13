# 🔑 SSH hardening

How I secured shell access to the Pi: key-only login, no passwords, and no port ever exposed to the internet.

## Key-based authentication (no passwords)

Logging in with an SSH key instead of a password means there is no password to brute-force, and I never type one.

Generated an **Ed25519** key on my MacBook (modern, short, fast):
```bash
ssh-keygen -t ed25519 -C "macbook"
```
Copied the **public** key to the Pi:
```bash
ssh-copy-id nichita@raspberrypi
```
Only the public key ever leaves the Mac. The private key (`~/.ssh/id_ed25519`) stays on the Mac, protected by a passphrase.

### Remembering the passphrase (macOS Keychain)
So the passphrase isn't typed on every connection, it's stored once in the macOS Keychain:
```bash
ssh-add --apple-use-keychain ~/.ssh/id_ed25519
```
`~/.ssh/config` on the Mac:
```
Host *
    AddKeysToAgent yes
    UseKeychain yes
    IdentityFile ~/.ssh/id_ed25519
```

## Disabling password login (key-only)

Once key login works, password authentication is turned off so **only** my key can get in. On the Pi, in `/etc/ssh/sshd_config.d/00-hardening.conf`:
```
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
```
Validate the config and reload, **while keeping the current session open**:
```bash
sudo sshd -t && sudo systemctl restart ssh
```
Then, in a *second* terminal, confirm key login still works and that password login is refused:
```bash
ssh nichita@raspberrypi                               # works (key)
ssh -o PubkeyAuthentication=no nichita@raspberrypi    # should be: Permission denied
```
> ⚠️ Always test a new login in a separate terminal before closing the one you have open — a typo here can lock you out of the Pi.

## Connecting

| From | Command |
|---|---|
| Home (same network) | `ssh nichita@raspberrypi` (or `raspberrypi.local`) |
| Away | Tailscale on → `ssh nichita@raspberrypi` (MagicDNS) or the `100.x` address |

No port is forwarded on the router — remote SSH only works through the [Tailscale](../tailscale/) tunnel, so the Pi's SSH is never exposed to internet-wide scanning.

## Login alerts

Every SSH login and logout triggers a Telegram message (user, source IP, time), so I'd immediately notice a connection I didn't make. It's a small PAM-triggered script that reuses the bot's config — see [`../telegram-bot/`](../telegram-bot/) (`ssh-telegram.sh`).
