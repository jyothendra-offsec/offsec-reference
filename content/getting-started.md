---
title: Getting started
description: What this reference covers, how it is organised, how to read the commands and placeholders, and what the class and verification badges mean.
type: guide
origin: README.md
related:
  - methodology
  - content-policy
  - sources-and-credits
---

A study and reference guide for offensive security engineers and the defenders
who work with them — enumeration, privilege escalation, Active Directory,
pivoting/tunneling, and post-exploitation. This is the kind of reference you
keep open during an **authorized** penetration test, a lab exercise, or while
studying for OSCP / OSEP / CRTP / PNPT.

> [!IMPORTANT]
> **Scope / authorization.** Run commands only against systems you own or are
> explicitly contracted to test, with a signed scope/RoE. Unauthorized use is a
> crime in most jurisdictions. Nothing here is destructive (no ransomware/DoS),
> and it is not a tool for mass or indiscriminate targeting. The
> [content policy](content-policy.md) explains what each page may contain.

## How the reference is organised

Each category below is split into short, focused pages. Start from a category
page to see what it contains, or use the search box (shortcut: `/`) to search
every heading, tool and command.

| Category | Covers |
|----------|--------|
| [Information gathering](information-gathering/index.md) | OSINT, DNS, scanning, per-service and web enumeration |
| [Web application security](web-security/index.md) | Injection, file handling, access control and vulnerable components |
| [Initial access](initial-access/index.md) | Phishing and malicious documents, as concepts with detections |
| [Defense evasion](defense-evasion/index.md) | How antivirus, AMSI, AppLocker and EDR work and how evasion is detected |
| [Credentials and authentication](credentials/index.md) | Password attacks, cracking, NTLM, Kerberos and credential stores |
| [Linux security](linux-security/index.md) | Linux local configuration review and privilege escalation |
| [Windows security](windows-security/index.md) | Windows local configuration review and privilege escalation |
| [Privilege escalation](privilege-escalation/index.md) | Linux and Windows checklists |
| [Active Directory](active-directory/index.md) | AD: Kerberoast, AS-REP, DCSync, delegation, ACLs, ADCS |
| [Database security](database-security/index.md) | MSSQL, MySQL and PostgreSQL assessment |
| [Tunneling and pivoting](tunneling-and-pivoting/index.md) | SSH, chisel, ligolo-ng, socat, proxychains, port fwd |
| [Post-exploitation](post-exploitation/index.md) | Shells, file transfer, situational awareness, evidence handling |
| [Security tools](tools/index.md) | Every tool mentioned, with official links and checked options |

## How to use

1. **Enumerate before you escalate.** The privilege escalation categories start with enumeration — run those first and let the output tell you which path applies.
2. Prefer automated enumeration scripts (LinPEAS/WinPEAS/BloodHound) to get a
   map, then fall back to the manual checks here to confirm each finding.
3. Read the **Detection opportunities** and **Mitigation** sections of each
   page: they are what turns a finding into a useful report.
4. The [methodology](methodology.md) page links the categories into a single
   assessment checklist.

## Placeholders

Values you supply are written in angle brackets. They are not valid shell
syntax, so a block pasted without substitution fails instead of running
against the wrong host.

| Placeholder | Meaning |
|---|---|
| `<target>` | Host name or IP address of an in-scope system |
| `<cidr>`, `<internal-cidr>` | An in-scope address range, for example `192.0.2.0/24` |
| `<domain>` | DNS or Active Directory domain name |
| `<dc>` | A domain controller's host name or address |
| `<user>`, `<password>` | Credentials issued for the assessment |
| `<port>`, `<local-port>`, `<remote-port>` | TCP or UDP port numbers |
| `<jump-host>` | A host you are authorized to use as a pivot |
| `<url>` | A full in-scope URL, for example `https://app.example.com/` |
| `<wordlist>` | Path to a wordlist, for example from SecLists |
| `<file>`, `<folder>` | Local paths |

## Conventions

- Each code block is labelled with the shell or language it is written for,
  and with its class. Blocks with a **Copy** button hold only the command, with
  no prompt.
- Where a command runs matters: the text before a block says whether it runs on
  your assessment workstation, on the target, or on a pivot host.
- `...` inside a block marks output that was left out.
- Tool names link to the [Security tools](tools/index.md) reference, which
  lists each tool's official documentation, source and checked options.

## Verification status

Tool options were checked against each tool's help output or official
documentation, but the command lines have not all been re-run in a lab, so
every technical page is marked **Unverified**. Lines with a known or suspected
problem carry a **Needs review** note that explains the concern. Check a
command against the tool's own documentation before you rely on it.

## Page review states

| State | What the reader can rely on |
| --- | --- |
| Unverified | The page has no recorded technical verification. |
| Needs review | A reviewer has identified a specific problem or stale assumption. |
| Verified | A reviewer recorded a dated result, environment and source. Check that the environment matches yours. |
| Deprecated | Historical material is retained so earlier references can still be understood. |

Start with a [study map](learning/security-plus.md), find a [review tool](catalog/tools.md), or follow a [finding through retest](reporting/retest.md).

## Common tool sources (download to your own box)

The [Security tools](tools/index.md) reference lists every tool with its
official documentation and repository. The most used community references:

- PEASS-ng (LinPEAS / WinPEAS): <https://github.com/peass-ng/PEASS-ng>
- GTFOBins: <https://gtfobins.github.io> — LOLBAS: <https://lolbas-project.github.io>
- PayloadsAllTheThings: <https://github.com/swisskyrepo/PayloadsAllTheThings>
- Impacket: <https://github.com/fortra/impacket>
- BloodHound / SharpHound: <https://github.com/SpecterOps/BloodHound>
- chisel: <https://github.com/jpillora/chisel> — ligolo-ng: <https://github.com/nicocha30/ligolo-ng>
