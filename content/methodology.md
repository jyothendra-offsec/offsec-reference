---
title: Assessment methodology
description: The phases of an authorized assessment from scope to report — rules of engagement, reconnaissance, service and web enumeration, initial access, privilege escalation, Active Directory, post-exploitation and reporting — with the questions to ask at each step and links to the pages that answer them.
type: overview
class: sensitive
status: unverified
related:
  - getting-started
  - reporting
  - information-gathering/index
  - web-security/index
  - privilege-escalation/index
  - active-directory/index
  - post-exploitation/index
references:
  - nist-800-115
  - owasp-wstg
  - mitre-attack
  - hacktricks
---

This page links the categories of the reference into one flow. It follows
the shape of a typical internal or lab assessment; real engagements add
or drop phases according to the agreed scope. Every phase assumes written
authorization that names the targets, the techniques allowed, the testing
window and the people to call when something breaks.

The OSCP notes' methodology chapter (19) is the source for the order and
many of the questions. Its exam-specific advice (default passwords such as
`[boxname]:admin`, "the machine is designed to be vulnerable") is left out,
and its commands are on the topic pages, corrected.

## 1. Scope and rules of engagement

- Which addresses, host names, applications and accounts are in scope, and
  which are explicitly out (third-party services, production databases,
  other tenants)?
- Which techniques are allowed: password guessing and its limits, denial
  of service (usually never), social engineering, changes to hosts?
- When may testing run, at what rate, and from which source addresses?
- How are credentials, captured data and evidence stored and destroyed?

Record the answers before sending the first packet. The
[NIST SP 800-115](https://csrc.nist.gov/pubs/sp/800/115/final) guide
describes the planning steps in detail.

## 2. Reconnaissance

- Passive first: DNS, certificates, public code and documents, search
  engines. [Passive OSINT](information-gathering/passive-osint.md),
  [DNS enumeration](information-gathering/dns-enumeration.md).
- Then active discovery: live hosts and open ports, at an agreed rate.
  [Network scanning](information-gathering/network-scanning.md).
- Make a list of every entry point (host, port, service, version) and keep
  it current; the rest of the assessment works from it.

## 3. Service enumeration

For each open port (notes 19.1.2):

- **Identify:** banner, product and version. A version string is the key
  to everything after it.
- **Purpose:** what does the service do, and what could someone read,
  change or decrypt through it? Does it share accounts with other services?
- **Access:** does it allow anonymous or guest access (FTP, SMB, LDAP,
  RPC, Redis, rsync null sessions)? Are vendor default credentials still
  set? [Default credentials](credentials/default-credentials.md).
- **Known issues:** search the exact version in vendor advisories, the NVD
  and exploit databases; read every error message and path it returns.
- **Files:** anything downloadable (documents, binaries, backups, images,
  captures) is reviewed for credentials, internal names and versions.

The per-protocol checks are in the [Information gathering](information-gathering/index.md)
section: [Windows network services](information-gathering/windows-network-services.md),
[Directory services](information-gathering/directory-services.md),
[Mail services](information-gathering/mail-services.md),
[Remote access services](information-gathering/remote-access-services.md)
and [Other services](information-gathering/other-services.md).

## 4. Web applications

Notes 19.2: identify the technology and CMS, read the source and
JavaScript, enumerate directories and parameters, map users, test
authentication, file upload and input handling. The
[OWASP Web Security Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
is the reference checklist. See [Web application security](web-security/index.md)
and [Web enumeration](information-gathering/web-enumeration.md).

## 5. Initial access

How a first foothold is obtained in the agreed scope: a valid credential,
a vulnerable service or web application, or a client-side test.
[Initial access](initial-access/index.md) and
[Credentials](credentials/index.md).

## 6. Local privilege escalation

Enumerate, then work through the checklist for the operating system:
[Linux checklist](privilege-escalation/linux-checklist.md),
[Windows checklist](privilege-escalation/windows-checklist.md). The
principles are in [Privilege escalation](privilege-escalation/index.md).

## 7. Active Directory

Notes 19.4 split this into three stages:

- **First domain-joined host:** enumerate the domain with the account you
  have — users, groups, computers, SPNs, ACLs, GPOs, AD CS — and collect
  BloodHound data. [AD enumeration](active-directory/enumeration.md).
- **Moving between hosts:** reuse of credentials and hashes, and which
  protocols each host accepts. [Lateral movement](active-directory/lateral-movement.md).
- **Domain controller:** the paths that end in domain compromise
  (roasting, ACL abuse, delegation, AD CS, replication rights) and how
  defenders see them. [Active Directory](active-directory/index.md).

## 8. Post-exploitation

Situational awareness on each host, reaching networks behind it, and
collecting proof of impact without harming data.
[Post-exploitation](post-exploitation/index.md),
[Tunneling and pivoting](tunneling-and-pivoting/index.md). Record every
change for clean-up: [Evidence and clean-up](post-exploitation/evidence-and-cleanup.md).

## 9. Reporting and debrief

Write findings as you go, with evidence, and finish with an executive
summary, findings with reproduction steps and remediation, and a debrief.
[Reporting](reporting.md).
