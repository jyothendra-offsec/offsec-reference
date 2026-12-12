---
title: Web application enumeration
description: Fingerprint web servers and frameworks, test HTTP methods, discover directories and files with ffuf, Gobuster, feroxbuster and others, scan CMSs, find exposed .git folders, WebDAV and APIs, and build wordlists.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §5
related:
  - information-gathering/vulnerability-scanning
  - web-security/index
  - web-security/file-upload
  - web-security/vulnerable-components
references:
  - owasp-wstg
  - attack-t1595
  - attack-t1190
  - cwe-527
  - rfc-9110
  - rfc-4918
  - seclists
  - portswigger-access-control
---

## Overview

Web enumeration maps what a web server exposes before any vulnerability is
tested: the server and framework, the HTTP methods it accepts, its
directories, files and virtual hosts, the content management system and its
plugins, and any APIs. Most of it is automated with wordlists, so the
choices that matter are the wordlist, the extensions, the filters for
"not found" responses and the request rate.

## Purpose

- Identify the technology stack and versions to research.
- Find content not linked from the site: admin panels, backups, old
  versions, configuration files, exposed version-control folders.
- Enumerate CMS plugins and themes, which are the most common source of
  known vulnerabilities.
- Find methods and endpoints (WebDAV, APIs) that accept writes.

## Technical explanation

### Fingerprinting

Response headers (`Server`, `X-Powered-By`, cookies such as `PHPSESSID` or
`JSESSIONID`), default error pages, favicon hashes and HTML generator tags
identify the server and framework. WhatWeb and Wappalyzer match hundreds of
such signatures. Version numbers are hints, not proof: back-ported patches
leave old version strings in place.

### HTTP methods

An `OPTIONS` request asks the server which methods a resource allows (the
`Allow` header). `PUT`, `DELETE`, `MOVE` or `MKCOL` indicate WebDAV or a
misconfigured handler. Servers do not always answer `OPTIONS` truthfully, so
confirm with the method itself only where the scope allows writing.

### Content discovery

Discovery tools request each word in a wordlist (optionally with
extensions) and report responses that differ from "not found". Many
applications return `200` for missing pages, or a redirect to a login page;
filter by response size, word count or status, or let the tool
auto-calibrate. Recursive scanning finds nested folders but multiplies the
number of requests. Virtual-host discovery sends the same request with
different `Host` headers to find sites that share an address.

### Exposed version control

A reachable `/.git/` folder lets anyone rebuild the repository, including
history, configuration files and credentials that were later deleted.
Confirming the exposure takes one request for `/.git/HEAD`. Rebuilding the
repository (git-dumper and similar tools) downloads the client's source
code, so do it only when the scope explicitly allows it.

### Content management systems

WordPress, Drupal and Joomla expose versions in generator tags, readme files
and asset paths. WPScan enumerates plugins, themes and users, and with an API
token matches them against its vulnerability database. Plugin detection is
passive by default; `aggressive` mode requests each plugin's files and is
much louder. Password guessing against `wp-login.php` or XML-RPC is a
password attack, covered on [Password attacks](../credentials/password-attacks.md).

### WebDAV

WebDAV (RFC 4918) extends HTTP with methods to create, move and lock
resources. Nmap's `http-webdav-scan` lists the allowed methods. If
authenticated users may upload files that the server then executes (for
example `.aspx` on IIS), WebDAV becomes a path to code execution; that is
covered as a concept on [File upload](../web-security/file-upload.md).

### APIs

APIs announce themselves through paths such as `/api/`, `/v1/`,
`/swagger.json`, `/openapi.json` or `/graphql`. An index endpoint that lists
other endpoints, or a published OpenAPI document, maps the whole surface.
Enumerate methods per endpoint and check which ones require authentication;
see [Access control](../web-security/access-control.md).

### Wordlists

SecLists' `Discovery/Web-Content` lists (`common.txt`, `big.txt`,
`raft-*`) and the older DirBuster lists (`directory-list-2.3-medium.txt`)
cover most needs. A site-specific list built from the site's own words
(CeWL, `html2dic`) helps with names that appear in content.

## Relevant tools

| Tool | Use |
|---|---|
| [curl](tool:curl) | Headers, methods, single requests |
| [WhatWeb](tool:whatweb), [Wappalyzer](tool:wappalyzer) | Technology fingerprinting |
| [ffuf](tool:ffuf) | Fast fuzzing of paths, parameters and virtual hosts |
| [Gobuster](tool:gobuster) | Directory, DNS and virtual-host modes |
| [feroxbuster](tool:feroxbuster) | Recursive content discovery |
| [dirsearch](tool:dirsearch), [DIRB](tool:dirb), [Wfuzz](tool:wfuzz) | Alternative discovery tools |
| [WPScan](tool:wpscan), [droopescan](tool:droopescan) | WordPress and Drupal scanners |
| [Nikto](tool:nikto) | Checks for dangerous files and outdated servers |
| [git-dumper](tool:git-dumper) | Rebuilds an exposed repository (described, not shown) |
| [cadaver](tool:cadaver) | Command-line WebDAV client |
| [CeWL](tool:cewl) | Wordlist from a site's content |
| [Burp Suite](tool:burp-suite) | Intercepting proxy for manual testing |
| [SecLists](tool:seclists) | Wordlists |

## Safe technical references

### Fingerprinting and methods

```bash
curl -sI https://<host>/
curl -s -i -X OPTIONS https://<host>/
whatweb -a 3 https://<host>/
nmap -p 80,443 --script http-headers,http-methods,http-title <target>
```

### Directories and files

```bash
ffuf -u https://<host>/FUZZ -w <wordlist> -t 10 -ac -o scans/<host>-ffuf.json
ffuf -u https://<host>/FUZZ -w <wordlist> -e .php,.txt,.bak -mc 200,301,302,401,403 -fs <size-of-not-found>
gobuster dir -u https://<host>/ -w <wordlist> -x php,txt -t 10 -o scans/<host>-gobuster.txt
feroxbuster -u https://<host> -w <wordlist> -x php,txt -t 10 --no-recursion -o scans/<host>-ferox.txt
dirsearch -u https://<host> -e php,html,js -w <wordlist>
dirb https://<host>/ <wordlist> -X .php,.txt -o scans/<host>-dirb.txt
```

Virtual hosts that share an address:

```bash
ffuf -u https://<target>/ -H 'Host: FUZZ.<domain>' -w <subdomain-wordlist> -ac
```

### Exposed .git folder

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://<host>/.git/HEAD
curl -s https://<host>/.git/config
```

A `200` with `ref: refs/heads/...` in `HEAD` confirms the exposure.

### CMS scanning

```bash
wpscan --url https://<host>/ --enumerate vp,u --api-token <token>
wpscan --url https://<host>/ --enumerate p --plugins-detection mixed
droopescan scan drupal -u https://<host>/
```

### WebDAV and APIs

```bash
nmap -p 80,443 --script http-webdav-scan <target>
cadaver https://<host>/<dav-path>/
curl -s https://<host>/api/ | jq .
curl -s https://<host>/openapi.json | jq '.paths | keys'
```

### Wordlists from site content

```bash
cewl -d 2 -w scans/<host>-words.txt --with-numbers https://<host>/
john --wordlist=scans/<host>-words.txt --rules --stdout > scans/<host>-words-rules.txt
```

## Important parameters

| Parameter | Tool | Meaning |
|---|---|---|
| `-u`, `-w` | ffuf, gobuster, feroxbuster, dirsearch | Target URL and wordlist (`FUZZ` marks the position in ffuf) |
| `-e` / `-x` / `-X` | ffuf / gobuster, feroxbuster / dirb | Extensions to append |
| `-mc`, `-fc`, `-fs`, `-ac` | ffuf | Match codes, filter codes, filter size, auto-calibrate |
| `-s`, `-b` | gobuster | Positive and negative status codes (`-b` defaults to 404) |
| `-t` | most | Concurrent requests; keep it low on production sites |
| `--no-recursion`, `--insecure` | feroxbuster | Disable recursion; skip TLS validation |
| `-H 'Host: FUZZ.<domain>'` | ffuf | Virtual-host discovery |
| `-a 1-4` | whatweb | Aggression level; 3 and 4 send extra requests |
| `--enumerate vp,ap,u` | wpscan | Vulnerable plugins, all plugins, users |
| `--plugins-detection` | wpscan | `passive` (default), `mixed`, `aggressive` |
| `-d`, `-w`, `--with-numbers` | cewl | Spider depth, output file, keep words with digits |

## Common mistakes

- Gobuster refuses `-s 200` while the default negative list (`-b 404`) is
  also set; pass `-b ''` with `-s`, or filter with `-b` alone.
- DIRB's `-N` needs a status code argument (`-N 302`), and old WPScan syntax
  (`-u`, `-w`) was replaced by `--url`, `-U` and `-P`.
- Recursing with a large wordlist and many threads against production sites.
  Start non-recursive with a small list, then target the folders you find.
- Ignoring `403` responses: a forbidden folder exists, and its contents may
  be reachable.
- Trusting `OPTIONS`. Confirm methods only where the scope allows writes.
- Copying exposed source code without permission. Confirm the exposure and
  report it.

## Detection opportunities

- High rates of `404` responses and sequential wordlist paths from one client
  in web server logs; WAF rate-limit events.
- Tool user agents (`gobuster`, `Fuzz Faster U Fool`, `WPScan`, `Nikto`)
  unless changed.
- Requests for `/.git/`, `/.env`, `/backup.zip`, `/wp-content/plugins/*/readme.txt`
  across many names.
- `OPTIONS`, `PROPFIND` and `PUT` requests from outside expected clients.

## Mitigation

- Remove default files, sample applications, backups and version-control
  folders from web roots; deny `/.git/` and dot-files at the server.
- Suppress version banners and detailed error pages.
- Disable WebDAV and unused methods; never let uploaded files execute.
- Keep CMS cores, plugins and themes updated, and remove unused plugins.
- Rate-limit and alert on discovery patterns at the WAF or reverse proxy.
- Require authentication on APIs and do not publish internal API
  documentation.
