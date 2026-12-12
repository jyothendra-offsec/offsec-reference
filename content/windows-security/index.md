---
title: Windows security
description: How local privilege escalation works on Windows hosts — tokens and privileges, services, registry settings, scheduled tasks, UAC, missing updates and stored credentials — the order in which to check for them, and the pages that cover each with read-only checks, detection and hardening.
class: sensitive
status: unverified
related:
  - privilege-escalation/windows-checklist
  - credentials/windows-credential-stores
  - credentials/credential-hunting
  - active-directory/index
  - defense-evasion/index
  - tools/index
references:
  - attack-t1068
  - attack-t1548
  - attack-t1543-003
  - attack-t1574-001
  - lolbas
---

On a Windows host, a low-privileged user becomes an administrator or SYSTEM
in a handful of ways: a privilege in the user's token that lets it act as
another user (typical of service accounts); a service, scheduled task or
autorun entry that runs as SYSTEM and starts a file or reads a registry key
the user can change; a policy such as AlwaysInstallElevated; credentials
left in files, the registry or history; an administrator's session at
Medium integrity that UAC does not really separate; or a missing update for
a kernel or component vulnerability.

This section is organised by mechanism. Each page explains how the
mechanism works, gives read-only commands that show whether a host is
exposed, and lists what defenders can observe and change. Exploitation
steps from the source notes (payload executables, added administrator
accounts, Potato exploit runs) are described in prose and not reproduced as
commands. See the [content policy](../content-policy.md#sensitive).

## Suggested order of checks

1. **Context.** Who you are, your groups and privileges, the build and the
   network: [Enumeration](enumeration.md).
2. **Token privileges.** `SeImpersonatePrivilege` and the other privileges
   that are equivalent to SYSTEM, typical of IIS and SQL Server service
   accounts: [Privileges and tokens](privileges-and-tokens.md).
3. **Things SYSTEM runs for you.** Services, their binaries, registry keys
   and paths ([Services](services.md)), AlwaysInstallElevated, autoruns and
   scheduled tasks ([Registry and scheduled tasks](registry-and-scheduled-tasks.md)).
4. **Stored credentials.** Files, histories, the registry and credential
   stores: [Credential hunting](../credentials/credential-hunting.md) and
   [Windows credential stores](../credentials/windows-credential-stores.md).
5. **Administrator at Medium integrity.** If you are already a local
   administrator: [User Account Control](user-account-control.md).
6. **Missing updates, last.** [Kernel and component vulnerabilities](kernel-vulnerabilities.md).
   Exploits for these can crash a production host.

Automated tools such as winPEAS and PrivescCheck cover most of these checks
at once; see [Assessment tools](assessment-tools.md) for what each one
does, the options that actually exist, and how to read the output. Remote
logons with credentials you hold are in [Remote access](remote-access.md).

## Pages in this section

| Page | Covers |
|---|---|
| [Enumeration](enumeration.md) | Identity, privileges, groups, build and patches, network listeners, software, processes, services and tasks |
| [Privileges and tokens](privileges-and-tokens.md) | Access tokens, every privilege in the notes' table (corrected), FullPowers, the Potato family, privileged built-in groups |
| [Services](services.md) | Service permissions, writable binaries and registry keys, unquoted paths, DLL search order hijacking |
| [Registry and scheduled tasks](registry-and-scheduled-tasks.md) | AlwaysInstallElevated, autoruns, credentials in the registry, scheduled tasks |
| [User Account Control](user-account-control.md) | Split tokens, integrity levels, auto-elevation bypasses as concepts, remote UAC |
| [Kernel and component vulnerabilities](kernel-vulnerabilities.md) | Build and patch inventory, WES-NG, CVE-2023-29360, PrintNightmare, HiveNightmare, Zerologon, Win32k |
| [Remote access](remote-access.md) | RDP, WinRM and OpenSSH: checks, connecting with given credentials, logon events |
| [Assessment tools](assessment-tools.md) | winPEAS, PowerUp, PrivescCheck, Seatbelt, SharpUp, and the dual-use bundles in the notes |

A short checklist version of this order is in
[Windows privilege escalation checklist](../privilege-escalation/windows-checklist.md).

## Sources

This section migrates chapter 7 of the OSCP notes ("Windows Privilege
Escalation") and 18.4 ("Connect to RDP"), chapter 7 and 8.6 of the OSEP
notes ("Privilege Escalation", "UAC Bypass") and the repository's earlier
`privilege-escalation/windows-privesc.md`. Credential material from those
chapters (7.2, 7.3, 7.10, 7.11) is in the
[Credentials](../credentials/index.md) section, and the defence-evasion
material from OSEP chapter 8 in [Defense evasion](../defense-evasion/index.md).
Corrections to the notes are stated on the page where the topic appears.
