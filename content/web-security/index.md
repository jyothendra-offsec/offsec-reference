---
title: Web application security
description: How common web vulnerabilities work — cross-site scripting, file inclusion, file upload, SQL injection, XXE, broken access control, command injection and known-vulnerable components — with detection and mitigation for each.
class: assessment
---

This section explains the web vulnerability classes covered in the source
notes. Each page describes the underlying flaw, how testers confirm it in an
authorized assessment, what it leaves in logs, and how to fix it. Exploitation
payloads are not reproduced; the pages link to vendor and OWASP guidance
instead.

> [!IMPORTANT]
> Test only applications that are in scope, with test accounts you were given.
> Many of these flaws change data or execute code on the server: agree in the
> rules of engagement which checks may run against production.

## Before testing

Map the application first with [Web application enumeration](../information-gathering/web-enumeration.md):
technologies and versions, content, virtual hosts, CMS plugins and APIs. The
pages below assume that map exists.

## Vulnerability classes

| Page | Flaw | CWE | Primary defense |
|---|---|---|---|
| [Cross-site scripting](cross-site-scripting.md) | Untrusted input rendered as script in another user's browser | [CWE-79](https://cwe.mitre.org/data/definitions/79.html) | Contextual output encoding, Content Security Policy |
| [File inclusion](file-inclusion.md) | User input chooses which file the server reads or executes | [CWE-98](https://cwe.mitre.org/data/definitions/98.html), [CWE-22](https://cwe.mitre.org/data/definitions/22.html) | Server-side allowlist of files; `allow_url_include` off |
| [File upload](file-upload.md) | Uploaded files stored where the server executes them | [CWE-434](https://cwe.mitre.org/data/definitions/434.html) | Allowlist types, rename, store outside the web root |
| [SQL injection](sql-injection.md) | Input changes the structure of a database query | [CWE-89](https://cwe.mitre.org/data/definitions/89.html) | Parameterized queries, least-privilege database accounts |
| [XML external entities](xml-external-entities.md) | XML parser resolves attacker-defined external entities | [CWE-611](https://cwe.mitre.org/data/definitions/611.html) | Disable DTDs and external entities in the parser |
| [Broken access control](access-control.md) | Objects reachable by changing an identifier (IDOR) | [CWE-639](https://cwe.mitre.org/data/definitions/639.html) | Per-object authorization checks on the server |
| [Command injection](command-injection.md) | Input reaches an operating-system shell | [CWE-78](https://cwe.mitre.org/data/definitions/78.html) | Avoid the shell; pass arguments as a list |
| [Vulnerable components](vulnerable-components.md) | Known CVEs in libraries and products (Log4Shell, HFS, CMS plugins) | [CWE-1104](https://cwe.mitre.org/data/definitions/1104.html) | Inventory, patching, prioritising known-exploited CVEs |

## Where related material lives

- Connecting to databases and database-level privilege escalation
  (`xp_cmdshell`, user-defined functions, impersonation):
  [Database security](../database-security/index.md).
- Reverse shells and file transfer after code execution:
  [Post-exploitation](../post-exploitation/index.md).
- Default and weak credentials on admin panels:
  [Default credentials](../credentials/default-credentials.md).

## Common detection sources

- Web server access logs and error logs; application logs with user IDs.
- A web application firewall such as ModSecurity with the
  [OWASP CRS](https://coreruleset.org/), whose rule groups map to the classes above
  (930 LFI, 931 RFI, 932 remote command execution, 933 PHP, 941 XSS,
  942 SQL injection, 944 Java).
- Process creation on the web server (a web server spawning a shell is
  rarely legitimate) and file-integrity monitoring of web roots.
- Outbound connections from web and database servers.
