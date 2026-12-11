---
title: Getting started
description: What this reference covers, how it is organised, how to read the commands, and where the common tools come from.
origin: README.md
---

A command reference for offensive security engineers — enumeration, privilege
escalation, pivoting/tunneling, and post-exploitation. This is the kind of
cheat sheet you keep open during an **authorized** penetration test, a red-team
engagement, a CTF, or while studying for OSCP / CRTP / PNPT.

> [!IMPORTANT]
> **Scope / authorization.** Everything here is dual-use tradecraft that is
> publicly documented (HackTricks, PayloadsAllTheThings, GTFOBins, the OSCP/CRTP
> syllabi, tool docs). Run it only against systems you own or are explicitly
> contracted to test, with a signed scope/RoE. Unauthorized use is a crime in
> most jurisdictions. Nothing here is destructive (no ransomware/DoS), and it is
> not a tool for mass or indiscriminate targeting.

## How the reference is organised

Each category below is split into short, focused pages. Start from a category
page to see what it contains, or use the search box (shortcut: `/`) to search
every heading and command.

| Category | Covers |
|----------|--------|
| [Information gathering](information-gathering/index.md) | OSINT, DNS, scanning, per-service + web enum |
| [Linux privilege escalation](linux-privilege-escalation/index.md) | Linux local privesc |
| [Windows privilege escalation](windows-privilege-escalation/index.md) | Windows local privesc |
| [Active Directory](active-directory/index.md) | AD: Kerberoast, AS-REP, DCSync, delegation, ACLs, ADCS |
| [Tunneling and pivoting](tunneling-and-pivoting/index.md) | SSH, chisel, ligolo-ng, socat, proxychains, port fwd |
| [Post-exploitation](post-exploitation/index.md) | Looting, creds, lateral movement, persistence basics |

## How to use

1. **Enumerate before you escalate.** The privilege escalation categories start with enumeration — run
   those first and let the output tell you which exploit path applies.
2. Prefer automated enumeration scripts (LinPEAS/WinPEAS/BloodHound) to get a
   map, then fall back to the manual commands here to confirm and exploit.
3. Placeholders are in `UPPER_CASE` — `TARGET_IP`, `DOMAIN`, `USER`, `DC_IP`,
   `ATTACKER_IP`, etc. Substitute before running.

## Conventions

- `#` = root/SYSTEM shell, `$` = low-priv shell, `PS>` = PowerShell, `C:\>` = cmd.
- `attacker$` = your box (Kali/Parrot), `victim$` = the target.
- Other prompts name the host or tool a line runs in, for example `pivot$`,
  `pivot1$`, `ligolo>`, `meterpreter>`, and `msf>`.
- `...` inside a command marks arguments that were left out; complete them
  before running the line.
- Each code block is labelled with the shell or language it is written for.
  Blocks that mix prompts from several shells, or hold notes rather than
  commands, are labelled `text`.

## Verification status

The legacy command references await technical verification. Pages with known concerns are marked **Needs review**.
Lines with a known or suspected problem are left as they are and carry a
**Needs review** note that explains the concern. Check a command against the
tool's own documentation before you rely on it.

## Common tool sources (download to your own box)

- PEASS-ng (LinPEAS / WinPEAS): <https://github.com/peass-ng/PEASS-ng>
- GTFOBins: <https://gtfobins.github.io> — LOLBAS: <https://lolbas-project.github.io>
- PayloadsAllTheThings: <https://github.com/swisskyrepo/PayloadsAllTheThings>
- Impacket: <https://github.com/fortra/impacket>
- BloodHound / SharpHound: <https://github.com/SpecterOps/BloodHound>
- chisel: <https://github.com/jpillora/chisel> — ligolo-ng: <https://github.com/nicocha30/ligolo-ng>

## Page review states

| State | What the reader can rely on |
| --- | --- |
| Unverified | The page has no recorded technical verification. |
| Needs review | A reviewer has identified a specific problem or stale assumption. |
| Verified | A reviewer recorded a dated result, environment and source. Check that the environment matches yours. |
| Deprecated | Historical material is retained so earlier references can still be understood. |

Start with a [study map](learning/security-plus.md), find a [review tool](catalog/tools.md), or follow a [finding through retest](reporting/retest.md).
