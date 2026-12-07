---
title: External attack surface
description: Discover cloud storage, archived URLs, JavaScript endpoints, APIs, GraphQL schemas, WAFs and live web hosts across an organisation's internet-facing estate.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §7
related:
  - information-gathering/passive-osint
  - information-gathering/web-enumeration
  - web-security/access-control
references:
  - attack-t1593
  - attack-t1596
  - attack-t1595
  - owasp-wstg
  - cwe-200
---

## Overview

An organisation's external attack surface is everything reachable from the
internet: web sites and APIs, cloud storage buckets, forgotten subdomains,
and old URLs still served by current applications. External surface
discovery combines passive sources with light active checks to build that
list, then hands live targets to web enumeration.

## Purpose

- Find cloud storage (S3, Azure Blob, Google Cloud Storage) that is publicly
  readable.
- Recover old URLs, parameters and endpoints from web archives and
  JavaScript files.
- Identify APIs and GraphQL endpoints and their schemas.
- Record which hosts sit behind a WAF and take screenshots of every live web
  host for triage.
- Detect dangling DNS records that allow subdomain takeover.

## Technical explanation

### Cloud storage

Bucket names are global and often follow the company name. A bucket that
allows anonymous listing or reads exposes its files. Tools generate name
permutations from keywords and test each one against the providers'
endpoints. AWS's command-line client can list a bucket without credentials
using `--no-sign-request`, which proves anonymous access.

### Archived and embedded URLs

The Wayback Machine, Common Crawl and other archives record URLs a site
served in the past. Old endpoints often still work, and parameters in them
point to features worth testing. Single-page applications embed API paths in
their JavaScript bundles; crawling with JavaScript parsing extracts them.

### APIs and GraphQL

OpenAPI (Swagger) documents describe every REST endpoint and parameter. A
GraphQL endpoint with introspection enabled returns its whole schema to a
single query. Both should be disabled or restricted in production.

### WAFs and live hosts

A WAF changes responses to blocked requests and limits the rate of others;
knowing it is there explains odd results. Probing many host names for live
HTTP services and capturing screenshots makes it possible to triage
hundreds of sites in minutes.

### Subdomain takeover

When a DNS record (usually a CNAME) points to a third-party service that no
longer hosts the client's resource, anyone who claims that resource on the
service controls content under the client's name. Takeover checkers match
service fingerprints in the response. Report the record; do not claim the
resource unless the scope explicitly includes it.

## Relevant tools

| Tool | Use |
|---|---|
| [Amass](tool:amass) | Subdomain discovery |
| [curl](tool:curl) | Single requests to APIs and storage endpoints |
| [httpx](https://github.com/projectdiscovery/httpx) | Probe hosts for live HTTP services, titles and technologies |
| [katana](https://github.com/projectdiscovery/katana) | Crawler with JavaScript endpoint parsing |
| [gau](https://github.com/lc/gau) and [waybackurls](https://github.com/tomnomnom/waybackurls) | Archived URLs |
| [cloud_enum](https://github.com/initstring/cloud_enum) and [S3Scanner](https://github.com/sa7mon/S3Scanner) | Cloud storage discovery |
| [wafw00f](https://github.com/EnableSecurity/wafw00f) | WAF fingerprinting |
| [gowitness](https://github.com/sensepost/gowitness) | Web screenshots |
| [Arjun](https://github.com/s0md3v/Arjun) | HTTP parameter discovery |
| [subzy](https://github.com/PentestPad/subzy) | Subdomain takeover checks |

## Safe technical references

Cloud storage, without credentials:

```bash
cloud_enum -k <company> -k <domain>
s3scanner -bucket <bucket-name>
aws s3 ls s3://<bucket-name> --no-sign-request
```

Archived and crawled URLs:

```bash
gau --o scans/<domain>-urls.txt <domain>
waybackurls <domain> > scans/<domain>-wayback.txt
katana -u https://<host> -jc -silent
```

Endpoint strings in a JavaScript file you downloaded:

```bash
grep -oE '"/[a-zA-Z0-9_/.-]+"' <file>.js | sort -u
```

APIs and GraphQL introspection:

```bash
curl -s https://<host>/openapi.json | jq '.paths | keys'
curl -s https://<host>/graphql -H 'Content-Type: application/json' -d '{"query":"{__schema{types{name}}}"}' | jq .
```

Live hosts, WAFs, screenshots and takeover checks:

```bash
httpx -l scans/hosts.txt -sc -title -td -o scans/live.txt
wafw00f https://<host>
gowitness scan single --url "https://<host>"
subzy run --targets scans/subdomains.txt
```

## Important parameters

| Parameter | Tool | Meaning |
|---|---|---|
| `-k <keyword>` | cloud_enum | Keyword for bucket name permutations; repeatable |
| `--no-sign-request` | aws | Send the request without credentials |
| `-jc` | katana | Parse JavaScript files for endpoints |
| `-sc`, `-title`, `-td` | httpx | Status code, page title, technology detection |
| `--o <file>` | gau | Write results to a file |
| `--targets <file>` | subzy | List of subdomains to check |

## Common mistakes

- Testing assets the client does not own. Archives and certificate logs
  include third-party and former assets; confirm ownership before probing.
- Downloading bucket contents beyond what proves the exposure.
- Claiming a dangling resource to "prove" a takeover without permission.
- Treating archive URLs as live; filter them through a live-host check first.

## Detection opportunities

- Cloud provider access logs (S3 server access logs, CloudTrail data events,
  Azure Storage logs) show anonymous list and get requests.
- Web logs show crawler and probe user agents and requests for
  `openapi.json`, `swagger.json` and introspection queries.
- Monitoring of DNS records for CNAMEs that point to deprovisioned services.

## Mitigation

- Block public access at the account level for cloud storage (S3 Block
  Public Access, Azure storage account settings) and audit bucket policies.
- Disable GraphQL introspection and do not publish API documentation in
  production.
- Remove DNS records when the service they point to is deprovisioned.
- Keep an inventory of internet-facing assets with owners, and scan it
  continuously.
