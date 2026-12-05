---
title: Host discovery and port scanning
description: Find which hosts are alive, then scan TCP and UDP ports and fingerprint the services behind them.
status: unverified
origin: information-gathering/information-gathering.md §3–4
related:
  - information-gathering/service-enumeration
  - information-gathering/vulnerability-analysis
---

## Host discovery (which hosts are alive)

```bash
nmap -sn CIDR -oA sweep                         # ping sweep (no port scan)
nmap -sn -PE -PP -PS21,22,80,443,3389 CIDR      # mixed probes if ICMP filtered
fping -a -g CIDR 2>/dev/null                     # fast alive list
arp-scan --localnet                              # L2, same subnet (most reliable)
netdiscover -r CIDR
masscan CIDR -p80,443,445 --rate 1000 --open     # quick alive-by-port
```

## Port scanning

```bash
# Fast all-ports then targeted service scan (classic 2-step)
rustscan -a TARGET_IP --ulimit 5000 -- -sV -sC         # fast port find -> nmap
nmap -p- --min-rate 5000 -T4 TARGET_IP -oA allports     # all TCP ports
ports=$(grep -oP '^\d+(?=/tcp\s+open)' allports.nmap | paste -sd,)
nmap -p$ports -sV -sC -O -oA deep TARGET_IP             # versions + default scripts + OS

# UDP (slow — top ports only)
nmap -sU --top-ports 100 -T4 TARGET_IP -oA udp
nmap -sU -p53,67,69,123,161,500 TARGET_IP

# Full aggressive one-liner
nmap -A -p- -T4 TARGET_IP -oA full

# Mass scanning a range
masscan CIDR -p1-65535 --rate 10000 -oL masscan.txt
```
