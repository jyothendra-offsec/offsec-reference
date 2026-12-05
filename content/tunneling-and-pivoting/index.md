---
title: Tunneling and pivoting
description: "Forward ports and proxy traffic through a compromised host: SSH, chisel, ligolo-ng, socat, proxychains, gost, Windows-native tools, Metasploit, and DNS or ICMP tunnels."
origin: tunneling/tunneling-pivoting.md intro, §0, §10, Quick picker
---

Moving traffic through a foothold to reach internal networks you otherwise
can't touch.

> [!IMPORTANT]
> Authorized engagements / labs only.

> [!NOTE]
> Placeholders: `ATTACKER_IP`, `PIVOT_IP` (compromised host), `TARGET_IP`
> (internal), `PORT`.

## Concepts

- **Local forward**: open a port on *your* box → reaches a service through the pivot.
- **Remote forward**: open a port on the *pivot* → reaches back to your box.
- **Dynamic / SOCKS**: a SOCKS proxy on your box; tools reach the whole internal
  subnet via proxychains. This is what you usually want for broad access.

## Quick picker

- Have SSH on the pivot → **[ssh -D](ssh.md)** (SOCKS) or **[sshuttle](ssh.md#sshuttle-vpn-like-over-ssh-no-config-on-target)**.
- Only HTTP(S) egress, Linux or Windows pivot → **[chisel reverse](chisel.md)**.
- Need to nmap/scan a whole subnet naturally → **[ligolo-ng](ligolo-ng.md)**.
- Windows box, no uploads allowed → **[netsh portproxy](windows.md)** / **[plink](windows.md)**.

## Reaching internal web apps quickly

```bash
# Once SOCKS is up, point a browser via FoxyProxy at 127.0.0.1:1080, or:
proxychains4 curl -s http://TARGET_IP/
# Local forward a single internal web app to your browser without SOCKS:
ssh -L 8080:INTERNAL_WEB:80 -N USER@PIVOT_IP   # then http://127.0.0.1:8080
```
