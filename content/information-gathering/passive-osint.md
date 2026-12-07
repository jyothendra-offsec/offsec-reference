---
title: Passive OSINT
description: Learn about an organisation's domains, addresses, people and exposed services from public sources, without sending packets to the target.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §1
related:
  - information-gathering/dns-enumeration
  - information-gathering/external-surface
  - information-gathering/web-enumeration
references:
  - attack-t1593
  - attack-t1596
  - attack-t1589
  - certificate-transparency
  - owasp-wstg
  - nist-800-115
---

## Overview

Passive open-source intelligence (OSINT) collects what an organisation has
already published: domain registrations, certificates, search-engine results,
code repositories, document metadata and internet-wide scan data. It sends no
packets to the target's systems, so it can start before active testing is
approved and it does not appear in the target's logs.

## Purpose

- Build the list of domains, subdomains, address ranges and cloud services to
  confirm with the client before active testing.
- Find exposure that needs no scan at all: leaked credentials in public
  repositories, sensitive documents indexed by search engines, internal host
  names in certificates or document metadata.
- Give defenders the same view an outsider has, so they can reduce it.

## Technical explanation

### Registration and ownership

WHOIS records name the registrar, the registration dates, the name servers and
sometimes the registrant organisation. A WHOIS query on an IP address returns
the regional internet registry's allocation: the owning organisation, the
address block and the autonomous system (AS). Many registrars now redact
personal contact data.

### Search engines

Search engines index pages and files the organisation did not mean to
publish. Operators narrow results to one site, file type or title:

| Operator | Effect |
|---|---|
| `site:example.com` | Only results from that domain and its subdomains |
| `site:example.com -site:www.example.com` | Exclude the main site to surface other subdomains |
| `filetype:pdf` or `ext:pdf` | Only files of that type |
| `intitle:"index of"` | Directory listings |
| `inurl:admin` | URLs containing the word |

The Exploit Database maintains a catalogue of such queries, the
[Google Hacking Database](https://www.exploit-db.com/google-hacking-database).

### Certificate transparency

Public certificate authorities log every certificate they issue. Searching the
logs for a domain lists the host names that ever had a certificate, including
internal-sounding names that never appear in DNS zone files. crt.sh offers a
web interface and JSON output.

### Code and secret leaks

Public repositories, gists and paste sites expose configuration files, API
keys and internal host names. Secret scanners such as gitleaks and gitrob
search a repository's files and history for credential patterns. Scan only
repositories that belong to the organisation and are in scope.

### Internet-wide scan data

Shodan and Censys scan the internet continuously and index banners,
certificates and HTTP titles. Searching them by organisation, certificate
subject or address block shows exposed services without touching the target.
Netcraft's site report shows hosting history and technology. Mozilla
Observatory, [Security Headers](https://securityheaders.com/) and
[SSL Labs](https://www.ssllabs.com/ssltest/) grade a public site's headers and
TLS configuration from public data; SSL Labs connects to the site, so use it
only when the target is in scope.

### Document metadata

Office documents and PDFs carry author names, user names, software versions
and sometimes internal file paths. Reading the metadata of documents the
organisation already published reveals naming conventions for user accounts.

## Relevant tools

| Tool | Use |
|---|---|
| [whois](tool:whois) | Domain and IP registration records |
| [Amass](tool:amass) | Passive subdomain and ASN discovery from many sources |
| [Shodan](tool:shodan) | Search indexed banners and certificates |
| [ExifTool](tool:exiftool) | Read document and image metadata |
| [curl](tool:curl) | Query web APIs such as crt.sh |

## Safe technical references

Look up a domain's registration record, or ask a specific WHOIS server:

```bash
whois <domain>
whois -h <whois-server> <domain>
```

List host names from certificate transparency logs (crt.sh JSON output,
parsed with `jq`; `%25` is an encoded `%` wildcard):

```bash
curl -s "https://crt.sh/?q=%25.<domain>&output=json" | jq -r '.[].name_value' | sort -u
```

Read the metadata of a document the organisation published:

```bash
exiftool <document>
```

## Important parameters

| Parameter | Meaning |
|---|---|
| `whois -h <server>` | Query a specific WHOIS server instead of the default referral |
| `output=json` (crt.sh) | Machine-readable results; `name_value` holds the certificate names |
| `jq -r '.[].name_value'` | Print each name as raw text, one per line |

## Common mistakes

- Treating every certificate name as a live host. Certificates outlive hosts;
  confirm names with DNS before adding them to scope.
- Assuming a subdomain belongs to the client. Third-party services (mail,
  marketing, CDN) appear under the client's names; confirm ownership before
  testing.
- Running active tools during a passive phase. A "passive" mode in some tools
  still resolves names through the target's DNS servers.
- Keeping leaked credentials. Report where they were found; do not use or
  store them unless the rules of engagement say so.

## Detection opportunities

Passive collection is invisible to the target by design. What defenders can
watch instead is their own exposure:

- certificate transparency monitoring for unexpected certificates under their
  domains;
- secret-scanning alerts on public repositories (GitHub secret scanning,
  gitleaks in CI);
- alerts from Shodan Monitor or similar services when new ports appear;
- search-engine results for their domains with `filetype:` and `intitle:`
  queries, run on a schedule.

## Mitigation

- Remove internal host names from public certificates; use internal CAs for
  internal services.
- Strip metadata from documents before publication.
- Enable secret scanning and push protection on code repositories, and rotate
  any credential that was ever committed.
- Use registrar privacy and role addresses rather than named staff in
  registration records.
- Keep an inventory of internet-facing assets and compare it with what
  passive sources show.
