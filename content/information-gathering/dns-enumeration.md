---
title: DNS enumeration
description: Query a domain's records, test name servers for zone transfers and open recursion, find subdomains and service records, and run reverse lookups over a range.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §2
related:
  - information-gathering/passive-osint
  - information-gathering/network-scanning
  - information-gathering/directory-services
  - active-directory/enumeration
references:
  - attack-t1590
  - attack-t1596
  - rfc-5936
  - bind9-reference
  - ms-resolve-dnsname
  - nmap-nsedoc
---

## Overview

DNS maps names to addresses and also publishes where mail goes (MX), which
servers are authoritative (NS), policy text (TXT, including SPF and DMARC) and
where services live (SRV). Querying it is the first active step of an
assessment and often reveals hosts that scanning alone would miss. A DNS
server on port 53 of an internal host usually means a Windows domain
controller.

## Purpose

- Turn domain names into the address list to scan.
- Find subdomains, mail servers and service records.
- Check name servers for misconfigurations: zone transfers open to anyone,
  recursion for outside clients, and cache snooping.
- Locate Active Directory domain controllers through their SRV records.

## Technical explanation

### Record types

| Record | Holds | Why it matters |
|---|---|---|
| `A` / `AAAA` | IPv4 / IPv6 address | Hosts to scan |
| `NS` | Authoritative name servers | Servers to test for zone transfers |
| `MX` | Mail servers | Mail attack surface; see [Mail services](mail-services.md) |
| `TXT` | Free text: SPF, DMARC, domain verification tokens | Reveals mail providers and SaaS tenants |
| `SRV` | Service location, such as `_ldap._tcp.dc._msdcs.<domain>` | Finds domain controllers and other services |
| `PTR` | Reverse mapping from address to name | Names hosts found by a scan |
| `SOA` | Zone authority and serial | Primary name server and contact |

### Zone transfers

A zone transfer (AXFR, RFC 5936) copies a whole zone from one name server to
another. Servers should allow it only to their secondary servers. If any
authoritative server allows it to everyone, one query returns every record in
the zone. Test each NS record: they are often configured differently.

### Recursion and cache snooping

A server that answers recursive queries for outside clients can be abused for
amplification attacks. A query with the recursion flag cleared asks the server
to answer only from its cache, which shows whether someone recently resolved a
name (cache snooping). Both are findings on an internet-facing server.

### Subdomain discovery

Beyond records you can query directly, subdomains are found by brute force
(querying many candidate names from a wordlist), from certificate
transparency (see [Passive OSINT](passive-osint.md)), and by reverse lookups
over the organisation's address ranges. Brute force is active and noisy:
every guess is a query to the target's name servers.

### Windows and Active Directory

Domain controllers run DNS and register SRV records for LDAP, Kerberos and the
global catalog. Querying them from Windows uses `Resolve-DnsName` or
`nslookup`; from Linux, `dig` or `host` against the controller's address.

## Relevant tools

| Tool | Use |
|---|---|
| [dig](tool:dig) | Detailed queries, zone transfers, flags such as `+norecurse` |
| [host and nslookup](tool:nslookup) | Quick lookups; available almost everywhere |
| [Resolve-DnsName](tool:resolve-dnsname) | PowerShell DNS client on Windows |
| [DNSRecon](tool:dnsrecon) | Standard records, zone transfers, brute force, reverse ranges |
| [dnsenum](tool:dnsenum) | Records, zone transfers and wordlist brute force in one run |
| [Nmap](tool:nmap) | NSE scripts `dns-zone-transfer`, `dns-recursion`, `dns-nsid`, `dns-srv-enum`, `dns-brute` |

## Safe technical references

Query common record types (run from your assessment workstation):

```bash
host <domain>
host -t txt <domain>
dig +short NS <domain>
dig +short MX <domain>
dig <domain> TXT +noall +answer
```

Ask a specific name server, for example a domain controller:

```bash
dig @<dns-server> <domain> ANY
dig @<dns-server> _ldap._tcp.dc._msdcs.<domain> SRV
```

Test each authoritative name server for a zone transfer:

```bash
dig @<nameserver> <domain> AXFR
dnsrecon -d <domain> -n <nameserver> -t axfr
```

Check open recursion and cache snooping (recursion flag cleared):

```bash
dig @<dns-server> -t A +norecurse <name-to-check>
nmap -sU -p 53 --script dns-recursion,dns-nsid <dns-server>
```

Enumerate SRV records and test zone transfers with Nmap scripts:

```bash
nmap -p 53 --script dns-srv-enum --script-args dns-srv-enum.domain=<domain> <dns-server>
nmap -p 53 --script dns-zone-transfer --script-args dns-zone-transfer.domain=<domain> <dns-server>
```

Brute-force subdomains from a wordlist, and run reverse lookups over a range:

```bash
dnsrecon -d <domain> -D <wordlist> -t brt
dnsenum --dnsserver <dns-server> -f <wordlist> <domain>
dnsrecon -r <first-ip>-<last-ip>
nmap -sL -n <cidr>
```

`nmap -sL` lists targets without scanning them; drop `-n` to have Nmap
resolve each address to its PTR name.

From Windows PowerShell:

```powershell
Resolve-DnsName -Name <domain> -Server <dns-server> -DnsOnly
Resolve-DnsName -Name _ldap._tcp.dc._msdcs.<domain> -Type SRV
```

## Important parameters

| Parameter | Tool | Meaning |
|---|---|---|
| `@<server>` | dig | Query this server instead of the system resolver |
| `AXFR` | dig | Request a full zone transfer |
| `+short` | dig | Print only the answers |
| `+noall +answer` | dig | Hide everything except the answer section |
| `+norecurse` | dig | Clear the recursion-desired flag (cache snooping) |
| `-t <type>` | host, dnsrecon | Record type (host) or enumeration type (dnsrecon: `std`, `axfr`, `srv`, `brt`, `rvl`, `crt`, `snoop`) |
| `-n <server>` | dnsrecon | Name server to use |
| `-D <file>` | dnsrecon | Wordlist for `-t brt` |
| `-r <range>` | dnsrecon | Reverse lookup over a range |
| `-f <file>` | dnsenum | Subdomain wordlist |
| `-DnsOnly` | Resolve-DnsName | Use DNS only, not LLMNR or NetBIOS |

## Common mistakes

- Testing only one name server for zone transfers. Each NS record can be
  configured differently.
- Relying on `ANY` queries. Many servers now return a minimal answer to `ANY`
  (RFC 8482); query record types one by one.
- Brute-forcing a public name server at high speed. It is active testing,
  rate-limited by many providers, and logged.
- Forgetting wildcard records: if every name resolves, brute-force results
  are meaningless until the wildcard answer is filtered out.

## Detection opportunities

- AXFR requests from addresses that are not secondary servers (BIND query and
  transfer logs, Windows DNS analytical log).
- Bursts of NXDOMAIN responses from one client, the signature of subdomain
  brute force.
- Queries with the recursion flag cleared from external clients.
- Network sensors (Zeek `dns.log`, Suricata) flag zone transfers and high
  query rates from a single source.

## Mitigation

- Restrict zone transfers to named secondary servers (`allow-transfer` in
  BIND; *Zone Transfers* tab in Windows DNS), and use TSIG keys for
  transfers.
- Disable recursion on authoritative servers, or limit it to internal
  clients.
- Split internal and external DNS so internal names never appear in public
  zones.
- Rate-limit responses (Response Rate Limiting) on public servers.
