---
title: Network scanning
description: Find live hosts and open ports with Nmap, RustScan, Masscan and netcat, choose scan types and timing, run NSE scripts, and save output you can report from.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §3
related:
  - information-gathering/dns-enumeration
  - information-gathering/vulnerability-scanning
  - information-gathering/remote-access-services
  - methodology
references:
  - attack-t1046
  - attack-t1595
  - attack-t1018
  - nmap-book-man
  - nmap-scan-techniques
  - nmap-timing
  - nmap-output
  - nist-800-115
---

## Overview

Scanning turns an address range into a list of live hosts, open ports and
service versions. The usual pattern is two steps: a fast scan that finds open
ports across all 65,535 TCP ports, then a slower scan with version detection
and default scripts on only the ports that answered. UDP needs a separate,
targeted scan because it is slow and unreliable.

## Purpose

- Discover which hosts in scope are alive.
- Find every listening TCP port, and the UDP services that matter (DNS, SNMP,
  TFTP, NTP, IKE).
- Identify service versions and operating systems to drive enumeration of
  each service.
- Save results in formats that can be parsed, compared and attached to the
  report.

## Technical explanation

### Host discovery

On the local segment, ARP is the most reliable test because hosts must
answer it. Across routers, scanners send ICMP echo and timestamp requests and
TCP SYN or ACK probes to common ports. Hosts that block all of these look
down; `-Pn` skips discovery and scans every address, which is slower but
complete.

### Scan types

| Scan | How it works | Notes |
|---|---|---|
| TCP connect (`-sT`) | Completes the three-way handshake with the operating system's `connect()` | No special privileges; logged by the target application |
| SYN (`-sS`) | Sends SYN, reads SYN/ACK or RST, never completes the handshake | Needs raw sockets (root); default when privileged |
| UDP (`-sU`) | Sends protocol-specific payloads; silence means *open\|filtered* | Slow because closed ports are rate-limited ICMP replies |
| List (`-sL`) | Lists targets and resolves names; sends no probes to them | Useful to review scope |
| Ping (`-sn`) | Host discovery only, no port scan | Network sweep |

Through a SOCKS proxy or tunnel only full TCP connections work, so use `-sT`
with `-Pn`; see [Tunneling and pivoting](../tunneling-and-pivoting/index.md).

### Port states

Nmap reports *open*, *closed* (host answered with RST), *filtered* (no answer
or an ICMP unreachable, usually a firewall), and for UDP *open|filtered*.
`--reason` shows which response produced each state.

### Version and OS detection, scripts

`-sV` sends service probes and matches the responses against Nmap's
signature database. `-O` compares TCP/IP stack behaviour with known
fingerprints. The Nmap Scripting Engine (NSE) runs Lua scripts grouped into
categories (`auth`, `broadcast`, `brute`, `default`, `discovery`, `dos`,
`exploit`, `external`, `fuzzer`, `intrusive`, `malware`, `safe`, `version`,
`vuln`). `-sC` runs the `default` category. Scripts live in
`/usr/share/nmap/scripts/` on Kali and Debian; `--script-help` describes one
before you run it. Categories such as `brute`, `dos`, `exploit` and
`intrusive` can lock accounts or crash services, so keep to `default`,
`safe`, `discovery` and `version` unless the scope says otherwise.

### Speed

Timing templates `-T0` to `-T5` set probe timeouts, retries and parallelism.
`--min-rate` forces a minimum packet rate and `--max-retries` caps
retransmissions. Faster scans miss ports on congested or rate-limited
networks. RustScan and Masscan find open ports faster than Nmap by sending in
large batches, then hand the open ports to Nmap for detail.

### Without a scanner

On a host where you cannot install tools, netcat's zero-I/O mode (`-z`) or
PowerShell's `Test-NetConnection` check individual ports. They are slow and
best kept to a handful of ports. On a Windows foothold, PowerShell port
scanners such as PowerSploit's `Invoke-Portscan` do the same in bulk; they are
usually loaded straight into memory, which is itself a detection opportunity
(see [Windows enumeration](../windows-security/enumeration.md)).

## Relevant tools

| Tool | Use |
|---|---|
| [Nmap](tool:nmap) | Discovery, port scanning, versions, OS detection, NSE scripts |
| [RustScan](tool:rustscan) | Fast TCP port discovery that hands open ports to Nmap |
| [Masscan](tool:masscan) | Very fast asynchronous scanning of large ranges |
| [fping](tool:fping) | Parallel ICMP sweep |
| [arp-scan](tool:arp-scan) | Layer-2 host discovery on the local segment |
| [netcat](tool:netcat) | Single-port checks without a scanner |
| [AutoRecon](tool:autorecon) | Runs Nmap and per-service enumeration tools automatically |

## Safe technical references

Discover live hosts:

```bash
nmap -sn <cidr> -oA scans/sweep
nmap -sn -PE -PP -PS21,22,80,443,3389 <cidr>
fping -a -q -g <cidr>
sudo arp-scan --interface=<interface> --localnet
```

Two-step TCP scan: all ports first, then versions and default scripts on the
open ones:

```bash
nmap -p- --min-rate 1000 -T4 -oA scans/<host>-alltcp <target>
nmap -sV -sC -p <port-list> -oA scans/<host>-svc <target>
```

Build the port list from the grepable output of the first scan:

```bash
grep -oP '\d+(?=/open/tcp)' scans/<host>-alltcp.gnmap | paste -sd, -
```

UDP: the most common ports only, then specific services:

```bash
sudo nmap -sU --top-ports 100 -oA scans/<host>-udp <target>
sudo nmap -sU -p 53,69,123,161,500 <target>
```

OS detection and the reason for each port state:

```bash
sudo nmap -O --osscan-guess --reason <target>
```

NSE: read a script's description, then run it or a safe category:

```bash
nmap --script-help http-headers
nmap -p 80,443 --script http-headers <target>
nmap -sV --script "default and safe" <target>
```

RustScan: find open ports, then pass them to Nmap after `--`:

```bash
rustscan -a <target> -r 1-65535 -b 500 -- -sV -sC -oA scans/<host>
rustscan -a <target> -e 80,443 -g
```

Masscan for a large range at a low rate:

```bash
sudo masscan -p 22,80,443,445 --rate 100 <cidr> -oX scans/masscan.xml
```

Single ports without a scanner, from Linux and from Windows PowerShell:

```bash
nc -zv -w 2 <target> 20-25
nc -zvu -w 2 <target> 161
```

```powershell
Test-NetConnection -ComputerName <target> -Port 445
```

Extract live hosts from a grepable ping sweep:

```bash
nmap -sn <cidr> -oG scans/sweep.gnmap
grep Up scans/sweep.gnmap | cut -d " " -f 2
```

## Important parameters

| Option | Meaning |
|---|---|
| `-p-` | All ports, 1–65535 |
| `--top-ports <n>` | The *n* most common ports from Nmap's frequency list |
| `-sS` / `-sT` / `-sU` | SYN, connect and UDP scans |
| `-sV`, `-sC`, `-O` | Versions, default scripts, OS detection |
| `-A` | `-O -sV -sC --traceroute` together; slow on many ports |
| `-Pn` | Skip host discovery |
| `-n` | No DNS resolution (faster, quieter) |
| `--min-rate <n>`, `--max-retries <n>` | Minimum packets per second; retransmission cap |
| `-oN`, `-oG`, `-oX`, `-oA <base>` | Normal, grepable, XML, or all three |
| `--open`, `--reason` | Show only open ports; show why each state was chosen |
| RustScan `-b`, `-r`, `-e`, `-g` | Batch size, port range, excluded ports, grepable output |
| netcat `-z`, `-w`, `-u` | Zero-I/O scan, timeout, UDP |

## Common mistakes

- Trusting a fast scan's "no open ports". High rates drop probes on
  congested networks; confirm with a slower scan before concluding.
- Scanning UDP with `-p-`. It can take days. Use `--top-ports` and named
  service ports.
- Running `-A` or the `vuln` category against fragile systems (printers,
  OT devices) without checking the scope.
- Losing results. Always write `-oA` output; it is the evidence for the report.
- Mistyped rate options. The correct forms are `--min-rate 5000` and
  `--max-retries 1`; Nmap stops with "unrecognized option" on forms such as
  `--minrate-5000`.

## Detection opportunities

- Many connection attempts from one source to many ports or hosts in a short
  time: firewall deny logs, NetFlow, Zeek `conn.log` (`S0` and `REJ` states).
- SYN scans leave half-open connections; connect scans leave connection
  entries in application logs.
- IDS signatures for Nmap's OS detection probes and NSE user agents
  (`Mozilla/5.0 (compatible; Nmap Scripting Engine; ...)`).
- Windows Filtering Platform events 5156/5157 record allowed and blocked
  connections when that audit subcategory is enabled.

## Mitigation

- Default-deny firewall rules on hosts and between segments; expose only the
  services each segment needs.
- Segment management interfaces (RDP, SSH, WinRM, databases) away from user
  networks.
- Alert on scan patterns and rate-limit new connections at the perimeter.
- Run your own scheduled scans and compare results with the expected service
  inventory.
