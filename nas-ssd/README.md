# 1 TB SSD network storage (Samba)

## What it does
An external 1 TB SSD attached to the Pi works as always-on network storage. I can open it from my MacBook at home, and from anywhere through Tailscale.

## Hardware choices
- **Predator GM7 1 TB NVMe** in an **actively cooled USB enclosure**: NVMe drives throttle when hot, and an always-on drive in a small case needs airflow
- Pi connected with **Gigabit Ethernet** rather than Wi-Fi for stable transfer speeds

## Setup

### 1. Format as ext4
The SSD was reformatted to **ext4**, the native Linux filesystem: proper permissions, journaling, and better reliability than exFAT/NTFS on Linux.
```bash
lsblk                         # identify the disk
sudo mkfs.ext4 -L ssd /dev/sdX1
```

### 2. Mount at boot
```bash
sudo mkdir -p /mnt/ssd
sudo blkid /dev/sdX1          # copy the UUID
```
`/etc/fstab`:
```
UUID=<your-uuid>  /mnt/ssd  ext4  defaults,nofail  0  2
```
`nofail` lets the Pi still boot if the SSD is unplugged.

### 3. Share with Samba
See the sanitized config in [smb.conf.example](smb.conf.example).
```bash
sudo apt install samba
sudo smbpasswd -a <user>
sudo systemctl restart smbd
```

### 4. Connect
- **At home (macOS):** Finder → Go → Connect to Server → `smb://<pi-hostname>.local/ssd`
- **Remotely:** same, using the Pi's Tailscale name or 100.x address

## Security notes
- SMB is reachable only on the LAN and over Tailscale, **never port-forwarded**
- Guest access disabled; a dedicated Samba user with its own password
- Minimum protocol SMB2+ (SMB1 is insecure and disabled)

## Next steps
- Automated backups (the SSD is currently a single copy: **storage, not backup**)
