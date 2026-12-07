---
title: Restricted egress (DNS, ICMP and HTTP tunnels)
description: How tunnels carry traffic out of networks that allow only DNS, ICMP or web requests (dnscat2, iodine, ptunnel-ng, rpivot and Pivotnacci) explained as concepts, with tested capture filters and egress checks for finding them.
class: sensitive
status: unverified
origin: tunneling/tunneling-pivoting.md §9, §11; OSCP notes 10.3
related:
  - tunneling-and-pivoting/index
  - tunneling-and-pivoting/chisel
  - tunneling-and-pivoting/relays
references:
  - dnscat2
  - iodine
  - ptunnel-ng
  - rpivot
  - pivotnacci
  - attack-t1572
  - attack-t1071-004
  - attack-t1095
  - zeek-dns-log
---

## Overview

When a network blocks ordinary outbound connections, the protocols that
remain are often name resolution, ping, and web requests through a proxy.
Each can carry other traffic: data is encoded into DNS names and answers,
into the payload of ICMP echo packets, or into HTTP requests to a script on
a web server. These tunnels are slow and conspicuous, which is also what
makes them detectable.

The OSCP notes (10.3) and the earlier version of this page give dnscat2
server and client commands, a dnscat2 port forward, and rpivot commands.
They are not reproduced here: dnscat2 is a command-and-control tool, and
covert egress channels are kept at concept level on this site. The topics
are explained below together with how to find them.

One correction to the earlier page: it groups rpivot with Pivotnacci as
"SOCKS over HTTP through a web shell". According to its README, rpivot is a
Python 2 client that connects out to a server over its own TCP protocol
(optionally through an NTLM-authenticating HTTP proxy) and gives the server
a SOCKS4 proxy; it does not use a web shell. Pivotnacci is the one that
runs as a PHP, JSP or ASPX agent on a web server.

## Purpose

- Understand how DNS, ICMP and HTTP can carry other traffic out of a
  network.
- Check whether a network actually limits these channels.
- Recognise the traffic patterns these tools produce.

## Technical explanation

### DNS tunnels

A client inside the network sends queries for names under a domain whose
authoritative name server the operator controls, such as
`<encoded-data>.<domain>`. The organisation's own resolver forwards them
through the normal DNS hierarchy to that server, which answers with data
encoded in the response. No direct connection to the outside is needed: only
the internal resolver must be able to resolve external names.

- **dnscat2** builds an encrypted command-and-control channel this way, with
  sessions, a shell and port forwarding. Its README says it uses TXT, CNAME
  and MX records by default, encrypts traffic by default, and can also send
  queries straight to its server on UDP port 53 when no domain is
  delegated (which only works if direct outbound DNS is allowed).
- **iodine** carries whole IPv4 packets over DNS and gives both ends a
  tunnel interface. Its README states that the tunnelled data is not
  encrypted, and that the NULL and PRIVATE record types give the most
  bandwidth, with TXT, SRV, MX, CNAME and A as alternatives.

### ICMP tunnels

**ptunnel-ng** carries TCP connections in the payload of ICMP echo
request and reply packets. A proxy at the far end turns them back into TCP.
Its README notes it usually needs root, because it uses raw sockets. Echo
packets that carry data are larger than normal pings and arrive steadily in
both directions.

### HTTP tunnels through a web server

**Pivotnacci** places a small agent script on a web server that can reach
the internal network; a SOCKS server on the operator's side turns each
connection into HTTP requests to that agent. The traffic is inbound web
requests, which many networks allow, and the connections to internal
hosts come from the web server process.

## Relevant tools

- [dnscat2](tool:dnscat2).
- [tcpdump](tool:tcpdump) and [TShark](tool:wireshark-and-tshark), to capture and
  inspect DNS and ICMP traffic.
- [dig](tool:dig), to check which resolvers a host can reach.

## Safe technical references

These commands check egress controls and look for tunnelling traffic. They
were tested against a local DNS server and ICMP packets on a lab host.

Check whether a host can query an outside resolver directly. With direct
DNS blocked, this should time out:

```bash class=defensive
dig +short +time=2 +tries=1 @<external-resolver> example.com
```

Show DNS traffic that goes anywhere other than the approved resolver
(direct DNS to an outside server is one sign of a tunnel):

```bash class=defensive
tcpdump -n -i <interface> 'udp port 53 and not host <resolver>'
```

List the names and record types queried in a capture. Long, random-looking
labels under a single domain, and many TXT, NULL (type 10) or MX queries,
stand out:

```bash class=defensive
tshark -r <file> -Y 'dns.flags.response == 0' -T fields -e ip.src -e dns.qry.name -e dns.qry.type
```

Show ICMP packets larger than 200 bytes, which ordinary pings rarely send:

```bash class=defensive
tcpdump -n -i <interface> 'icmp and greater 200'
```

## Important parameters

| Command | Option | Meaning |
|---|---|---|
| `dig` | `@<server>` | Query this resolver instead of the system's |
| `dig` | `+time=2 +tries=1` | Give up after one two-second attempt |
| `tcpdump` | `-n` | Do not resolve addresses to names |
| `tcpdump` | `'udp port 53 and not host <resolver>'` | DNS not going to or from the approved resolver |
| `tcpdump` | `'icmp and greater 200'` | ICMP packets of 200 bytes or more |
| `tshark` | `-Y 'dns.flags.response == 0'` | Queries only, not responses |
| `tshark` | `-T fields -e …` | Print the chosen fields, tab-separated |

## Common mistakes

- Blocking outbound UDP 53 and assuming DNS tunnels are then impossible;
  tunnels through the internal resolver still work.
- Allowing ICMP echo to any outside address because "ping is harmless".
- Treating DNS logs only as an availability tool, so query names are never
  reviewed.
- Calling rpivot a web-shell tool; it needs an outbound TCP connection (or
  an HTTP proxy) from the client.

## Detection opportunities

- **DNS:** many queries for unique subdomains of one domain; labels close
  to the 63-character limit; high entropy or base32/base64-like names;
  unusual record types (TXT, NULL, PRIVATE type 65399) in volume; steady
  query rates from one host. Zeek's `dns.log` records the query name, type
  and answer for each request.
- **ICMP:** echo traffic to outside addresses with payloads larger than a
  normal ping, or with changing payloads, in both directions for long
  periods.
- **HTTP agents:** new script files in a web root, and a web server process
  that starts connecting to many internal hosts and ports.
- **Host:** raw-socket use by non-system processes (ICMP tunnels), and
  unexpected interpreters (`python`, `ruby`) making steady DNS or network
  requests.

## Mitigation

- Let clients resolve only through internal resolvers, block direct
  outbound DNS, and apply DNS filtering or response policy zones to those
  resolvers.
- Block or rate-limit outbound ICMP to the internet; allow only what
  monitoring needs.
- Send web traffic through an authenticating proxy, and watch web roots for
  new or changed files.
- Collect DNS query logs centrally and alert on the patterns above.
