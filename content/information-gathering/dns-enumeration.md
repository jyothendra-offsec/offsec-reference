---
title: DNS enumeration
description: Record lookups, zone transfers, active subdomain and virtual-host brute forcing, and reverse DNS over a range.
status: unverified
origin: information-gathering/information-gathering.md §2
related:
  - information-gathering/passive-osint
  - information-gathering/service-enumeration
---

```bash
# Records
dig DOMAIN ANY +noall +answer
dig A DOMAIN; dig MX DOMAIN; dig NS DOMAIN; dig TXT DOMAIN
host -t ns DOMAIN; host -t mx DOMAIN
nslookup -type=any DOMAIN

# Zone transfer (often misconfigured)
dig axfr DOMAIN @ns1.DOMAIN
dnsrecon -d DOMAIN -t axfr
fierce --domain DOMAIN

# Subdomain brute force (active)
dnsrecon -d DOMAIN -D /usr/share/seclists/Discovery/DNS/subdomains-top1million-110000.txt -t brt
gobuster dns -d DOMAIN -w /usr/share/seclists/Discovery/DNS/subdomains-top1million-110000.txt
ffuf -w wordlist.txt -u http://DOMAIN -H "Host: FUZZ.DOMAIN"        # vhost fuzz
puredns bruteforce wordlist.txt DOMAIN -r resolvers.txt

# Reverse DNS over a range
for ip in $(seq 1 254); do host 10.10.10.$ip; done | grep -v "not found"
dnsrecon -r CIDR
```
