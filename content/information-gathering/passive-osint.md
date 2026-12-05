---
title: Passive OSINT
description: "Footprinting that sends no packets to the target: ownership and ASN lookups, certificate transparency and passive subdomain sources, search-engine dorks, leak and code searches, Shodan, and document metadata."
status: unverified
origin: information-gathering/information-gathering.md §1
related:
  - information-gathering/dns-enumeration
  - information-gathering/external-surface
---

```bash
# WHOIS / ownership / ASN
whois DOMAIN
whois TARGET_IP
amass intel -org "Target Company"              # org -> ASN/domains
curl -s "https://api.bgpview.io/asn/ASN/prefixes"

# DNS history / passive DNS
curl -s "https://crt.sh/?q=%25.DOMAIN&output=json" | jq -r '.[].name_value' | sort -u   # cert transparency = subdomains
dnsrecon -d DOMAIN
# Passive subdomain sources
subfinder -d DOMAIN -all -silent
amass enum -passive -d DOMAIN
assetfinder --subs-only DOMAIN
findomain -t DOMAIN

# Search-engine recon / Google dorking (run in browser or SearXNG)
#   site:DOMAIN -www           filetype:pdf site:DOMAIN
#   site:DOMAIN inurl:admin     intitle:"index of" site:DOMAIN
#   site:pastebin.com DOMAIN    site:github.com DOMAIN password

# Emails, names, hosts
theHarvester -d DOMAIN -b all
theHarvester -d DOMAIN -b bing,crtsh,duckduckgo,hackertarget

# Leaked creds / breaches (your own lab/authorized use)
#   haveibeenpwned (manual), dehashed (API), breach-parse against your wordlists

# Code / secret leaks
#   github-dorks, trufflehog, gitleaks against public repos in scope
trufflehog github --org=target-org
gitleaks detect --source . -v

# Shodan / Censys (passive external footprint)
shodan host TARGET_IP
shodan search "org:\"Target Company\""
shodan search "ssl.cert.subject.cn:DOMAIN"

# Metadata from public docs
exiftool downloaded_file.pdf
# metagoofil / FOCA to harvest usernames, software versions, paths
```
