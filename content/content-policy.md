---
title: Content policy
description: How every page and code block is classified, which classes may hold commands, how sensitive techniques are documented, and how placeholders and verification are marked.
type: guide
related:
  - getting-started
  - sources-and-credits
  - contributing
---

This reference supports authorized security education and defensive research:
coursework, lab study, assessments under a written scope, and the defensive
work that follows them. Each technical page and each code block carries one of
six classes. The class sets what the page may contain, and the build enforces
it, so a page cannot drift into step-by-step attack instructions.

> [!IMPORTANT]
> Use the commands here only on systems you own or are explicitly authorized
> to test, inside the scope and testing window you agreed. Unauthorized access
> to computer systems is a crime in most jurisdictions.

## Classes

| No. | Class | Commands allowed | Copy button | Typical content |
|---|---|---|---|---|
| 1 | [Administration](#administration) | Yes | Yes | Configuration review, built-in system tools, clients |
| 2 | [Defensive](#defensive) | Yes | Yes | Detection queries, audit settings, hardening |
| 3 | [Assessment](#assessment) | Yes | Yes | Read-only enumeration and scanning of in-scope systems |
| 4 | [Lab concept](#lab-concept) | Yes | No | Lab-only techniques such as tunnels and listeners, with explanation |
| 5 | [Sensitive](#sensitive) | No | No | Dual-use attack techniques: concept, detection and mitigation only |
| 6 | [Research](#research) | No | No | Historical vulnerabilities and research references |

A page's class is its most sensitive content. A code block may be the same
class as its page or a less sensitive one, never more: a Sensitive page can
hold a Defensive detection query, but an Assessment page cannot hold a
Sensitive block.

### Administration

General system administration: commands that read or change configuration
with tools the operating system or service ships with, such as `ss`, `id`,
`whoami /all` or a database client. These blocks have a copy button.

### Defensive

Defensive security: audit policy, logging configuration, detection queries
(KQL, Sigma, PowerShell event queries) and hardening settings. These blocks
have a copy button.

### Assessment

Read-only security assessment of systems in scope: port scans, service
banners, directory and share listings, configuration checks. The commands
read state; they do not change it or exploit anything. Scanning still
generates traffic and log entries, so run it only inside an agreed scope.
These blocks have a copy button.

### Lab concept

Techniques that are reasonable inside a training lab but should not be pasted
without understanding them, for example a port forward through a pivot host or
a listener for a lab exercise. Commands are shown with an explanation of each
part, and the block has no copy button.

### Sensitive

Sensitive dual-use techniques: credential theft, phishing and malicious
documents, payload delivery, reverse shells, persistence, security-control
bypass and exploitation. For these topics a page keeps the topic name and its
educational context and then explains:

- the underlying mechanism and why it works;
- what defenders can observe (event IDs, log sources, process and network
  patterns);
- the mitigations, with vendor documentation;
- the official tool documentation, for readers working in an authorized lab.

A Sensitive page holds no executable attack steps, payloads or exploit code.
Where a detection or hardening command helps, it appears as a Defensive or
Assessment block.

### Research

Historical or research references: retired vulnerabilities, proof-of-concept
research and background material. Pages describe the issue, the affected
versions, the fix and the detection, and link the advisory. No commands.

## Placeholders

Values you must supply are written in angle brackets, for example `<target>`,
`<domain>`, `<user>` or `<internal-cidr>`. They are not valid shell syntax, so
a block pasted without substitution fails instead of running against the
wrong host. The common placeholders are listed in
[Getting started](getting-started.md#placeholders).

No page contains real credentials, keys, hashes, internal addresses or other
data from a real environment. Example addresses use the documentation ranges
from RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`) and the
`example.com` domains.

## Verification and uncertainty

- Every option in the [Security tools](tools/index.md) reference was checked
  against the tool's own help output, manual page or official documentation;
  each entry names the source it was checked against.
- Technical pages are marked **Unverified** until their commands are re-tested
  in a lab. Check a command against the tool's documentation before relying
  on it.
- Where a statement could not be confirmed against a primary source, the page
  says so in a **Needs review** note rather than presenting it as fact.

## What this reference does not contain

- Weaponized payloads, shellcode, loaders, obfuscators or malware source.
- Step-by-step instructions for phishing, credential theft, persistence or
  bypassing security controls.
- Material from the source notes that reproduced third-party course content or
  operational lab data. See [Sources and credits](sources-and-credits.md).
- An interface that runs commands. The site is static HTML; copy buttons copy
  text to the clipboard and nothing else.
