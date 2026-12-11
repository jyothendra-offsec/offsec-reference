---
title: Extended external surface
description: Cloud storage discovery, JavaScript and historical URL mining, API and GraphQL discovery, WAF detection, technology fingerprinting, and screenshots.
status: needs-review
origin: information-gathering/information-gathering.md §10
related:
  - information-gathering/passive-osint
  - information-gathering/web-enumeration
---

## Cloud & storage asset discovery
```bash
cloud_enum -k DOMAIN -k companyname                # S3/GCS/Azure buckets & blobs
# S3
aws s3 ls s3://BUCKET --no-sign-request ; curl -s https://BUCKET.s3.amazonaws.com/
# Azure blob / GCP bucket brute via wordlists (e.g. with cloud_enum / s3scanner)
s3scanner scan --bucket BUCKET
```

## JS / endpoint / historical URL mining
```bash
katana -u https://TARGET -jc -silent              # crawl + JS endpoints
getallurls (gau) DOMAIN ; waybackurls DOMAIN      # archived URLs
subjs -i live.txt | grep -i DOMAIN                # find JS files
# extract endpoints/secrets from JS
cat app.js | grep -oE '"/[a-zA-Z0-9_/\.-]+"' | sort -u
```

> [!WARNING]
> **Needs review:** getallurls is run as `gau` (for example `gau DOMAIN`). `getallurls (gau)`
> names the tool; it does not run as written.

## API / GraphQL
```bash
# GraphQL introspection
curl -s https://TARGET/graphql -H 'Content-Type: application/json' \
  -d '{"query":"{__schema{types{name fields{name}}}}"}' | jq .
# Swagger / OpenAPI
curl -s https://TARGET/swagger.json ; curl -s https://TARGET/openapi.json
arjun -u https://TARGET/api/x                      # param discovery
```

## WAF / tech / screenshots
```bash
wafw00f https://TARGET
gowitness scan file -f live.txt                    # or aquatone / eyewitness
httpx -l hosts.txt -title -tech-detect -status-code -o live.txt
```
