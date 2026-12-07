---
title: Cross-site scripting (XSS)
description: Stored, reflected, DOM-based and blind XSS; why cookie flags limit but do not stop session abuse; how XSS defeats CSRF tokens; detection with CSP reports and WAF rules; output encoding and Content Security Policy.
class: sensitive
status: unverified
related:
  - web-security/index
  - web-security/access-control
  - information-gathering/web-enumeration
  - web-security/vulnerable-components
references:
  - owasp-cs-xss
  - owasp-cs-dom-xss
  - owasp-cs-csp
  - owasp-cs-session
  - owasp-cs-csrf
  - mdn-set-cookie
  - mdn-csp-header
  - cwe-79
  - cwe-1004
  - cwe-352
  - portswigger-xss
  - attack-t1539
  - attack-t1185
  - attack-t1059-007
  - owasp-wstg
  - owasp-crs
  - wordpress-hardening
  - payloadsallthethings
  - fuzzdb-tennc
  - xsstrike
  - pat-xss-injection
---

## Overview

Cross-site scripting happens when an application includes untrusted input in a
page without encoding it for the context it lands in, so the browser runs it
as script. The script runs with the victim's session on the vulnerable origin:
it can read the page, make requests as the user and, if cookies allow it, read
session cookies.

## Purpose

- Understand the three XSS types and where each is found.
- Know what cookie attributes do and do not protect.
- Recognise why XSS defeats anti-CSRF tokens.
- Detect attempts and exploitation, and fix the root cause.

## Technical explanation

### Types of cross-site scripting

| Type | Where the input travels | Typical location |
|---|---|---|
| Stored (persistent) | Saved by the server and rendered to every user who views it | Comments, profiles, support tickets, product reviews |
| Reflected (non-persistent) | Sent in a request and echoed in the immediate response | Search results, error messages, redirects |
| DOM-based | Read and written by client-side JavaScript; may never reach the server | URL fragments, `location`, `postMessage` handlers writing to `innerHTML` |

Stored XSS is usually the most serious because it fires for every visitor
without a crafted link. Characters that hint at missing encoding when
reflected unchanged include `<`, `>`, `'`, `"`, `{`, `}` and `;`. What matters is
the context: text that is safe in an HTML body can be dangerous inside an
attribute, a `<script>` block, a URL or a CSS value.

### Blind XSS

Blind XSS is stored XSS that renders somewhere the tester cannot see, such as
an administrator's ticket queue or a log viewer. It is confirmed out of band:
the injected script makes the viewer's browser fetch a resource from a server
the tester controls. Because the payload fires in real staff browsers, often
days later, it needs explicit scope approval and a cleanup plan.

### Session hijacking and cookie flags

Session cookies carry attributes that change what script injection can do:

| Attribute | Effect |
|---|---|
| `HttpOnly` | Script cannot read the cookie through `document.cookie` |
| `Secure` | Cookie is only sent over HTTPS |
| `SameSite` | Limits whether the cookie is sent on cross-site requests (`Lax` is the browser default when the attribute is missing) |

Without `HttpOnly`, injected script can read the session cookie and send it to
another host; the attacker then reuses the session. Testers check the flags in
the browser's developer tools or in `Set-Cookie` response headers.

### Same-origin requests despite HttpOnly

`HttpOnly` stops cookie theft, not session abuse. Injected script runs on the
same origin, so its requests carry the victim's cookies automatically. The
source notes demonstrate this against a WordPress plugin: script running in an
administrator's browser loads the "add user" page, reads the anti-CSRF nonce
from it, and submits the form to create a new administrator account. The
script was minified and encoded so it fit the injectable field.

The lesson is general: anti-CSRF tokens protect against other sites, not
against script already running on the site. Re-authentication for sensitive
actions and a strict Content Security Policy are what limit this.

### Automated discovery

Scanners and fuzzers send many candidate strings to each parameter and look
for unencoded reflection. The source notes use XSStrike and ffuf with the
XSS-RSnake list from FuzzDB. Automated results need manual confirmation, and
WAFs block bursts of script-like input quickly.

## Relevant tools

| Tool | Use here |
|---|---|
| [Burp Suite](tool:burp-suite) | Intercept requests, find reflection points, replay with changes |
| [XSStrike](tool:xsstrike) | Automated XSS detection (described, not reproduced) |
| [ffuf](tool:ffuf) | Parameter fuzzing with wordlists |
| [cURL](tool:curl) | Inspect response headers and cookie attributes |
| [JSCompress](tool:jscompress) | Online minifier the source used to shorten script; prefer local tools |

## Safe technical references

Check whether a site sends a Content Security Policy and how its cookies are
flagged:

```bash class=assessment
curl -sI https://<host>/ | grep -iE '^(content-security-policy|set-cookie|x-content-type-options):'
```

Map where a harmless, unique string is reflected before testing any special
characters. No markup is sent:

```bash class=assessment
curl -s 'https://<host>/search?q=refcheck7391' | grep -n 'refcheck7391'
```

Each hit shows the context (HTML text, attribute, script block) that output
encoding must handle.

Search web server access logs for common script-injection markers, including
URL-encoded forms (`<access-log>` is the log file path):

```bash class=defensive
grep -iE '(<|%3c)script|javascript(:|%3a)|on(error|load)(=|%3d)|document\.cookie' <access-log>
```

## Important parameters

| Control | Setting | Notes |
|---|---|---|
| Cookie | `HttpOnly; Secure; SameSite=Lax` or `Strict` | `SameSite=None` requires `Secure` |
| CSP | `script-src` with nonces or hashes | Avoid `'unsafe-inline'` and `'unsafe-eval'` |
| CSP | `object-src 'none'; base-uri 'none'` | Closes plugin and base-tag injection |
| CSP | `report-to` / `report-uri` | Sends violation reports: a detection source |
| Header | `X-Content-Type-Options: nosniff` | Stops browsers treating uploads as script |

## Common mistakes

- Testing only `<script>` tags. Attribute, JavaScript-string and URL contexts
  need different input, and filters often miss them.
- Treating `HttpOnly` as an XSS fix. It blocks cookie reading only; the
  WordPress case above works with `HttpOnly` set.
- The source says `HttpOnly` must be disabled for session hijacking; that is
  true for stealing the cookie, not for riding the session.
- Leaving blind-XSS payloads in production data after a test. They keep firing
  in staff browsers; record every injection point and remove it.
- Pasting proprietary client code into online tools such as JSCompress.

## Detection opportunities

- WAF rules: OWASP CRS rule group 941 (XSS) and anomaly scores per client.
- CSP violation reports (`report-to`) showing blocked inline script or
  unexpected script sources.
- Access logs with script markers (search above) and stored content containing
  `<script`, event-handler attributes or `javascript:` URLs.
- Browsers of staff making requests to unknown hosts right after viewing user
  content (proxy logs).
- WordPress and other CMSs: new administrator accounts, role changes and
  plugin installs that no administrator performed.

## Mitigation

- Encode output for its context; use templating that escapes by default.
- Sanitize user-supplied HTML with a maintained library (for example
  DOMPurify) when HTML must be allowed.
- Avoid dangerous DOM sinks (`innerHTML`, `document.write`, `eval`); use
  `textContent` and safe APIs.
- Deploy a nonce- or hash-based Content Security Policy and collect reports.
- Set `HttpOnly`, `Secure` and `SameSite` on session cookies.
- Require re-authentication for sensitive actions such as creating
  administrators.
- Keep CMS cores and plugins updated; remove unused plugins.
