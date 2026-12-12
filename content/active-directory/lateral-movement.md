---
title: Lateral movement
description: How SMB/RPC remote execution, WinRM and scheduled-task-based execution let an attacker move between hosts using a credential already obtained, and the logging that makes each visible.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md §1.4.11, §1.4.7
related:
  - active-directory/pass-the-hash
  - active-directory/netexec
  - active-directory/credential-access
references:
  - attack-t1021
  - attack-t1021-002
  - attack-t1021-006
  - attack-t1570
---

## Overview

Lateral movement is the use of a credential or ticket already obtained on
one host to reach another, via the same remote-execution mechanisms
administrators use every day — SMB/RPC-based remote service execution,
WinRM, and scheduled-task creation. None of these mechanisms is itself a
vulnerability; they are legitimate Windows remote-administration
protocols whose risk comes entirely from which account's credential is
driving them.

## Purpose

- Explain the three common remote-execution mechanisms and what each
  needs on the target.
- Explain the Kerberos ticket flow (`GetTGT`/`GetST`) that lets this work
  without repeatedly presenting a plaintext credential.
- Give detection signals specific to each execution mechanism.

## Technical explanation

### SMB/RPC-based remote execution

Classic remote execution (the mechanism behind tools historically modeled
on `psexec`) works by writing a service binary to the target over SMB,
then starting it via the Service Control Manager over RPC — requiring
local administrator rights on the target and leaving a service-creation
event on it. An `atexec`-style variant instead schedules a one-time task
via the Task Scheduler RPC interface, which still requires administrative
rights but produces a different, scheduled-task-specific log trail
instead of a service-creation one, and avoids writing an executable to
disk.

### WinRM

Windows Remote Management provides a scriptable remote shell over
HTTP(S), gated by membership in the local Administrators group or the
Remote Management Users group on the target — it requires no binary
drop and authenticates with the same credential types covered in
[Pass-the-hash](pass-the-hash.md) (including NTLM hash authentication
directly, where enabled).

### Kerberos-ticket-driven movement

Rather than re-presenting a password or hash at every hop, an attacker
holding a TGT can request a service ticket for each specific target
service (`GetST`-style S4U or ordinary TGS request) and use that ticket
with the mechanism above — the credential obtained once is reused, in
Kerberos's own native form, across however many hosts the account's
actual permissions allow.

## Relevant tools

- [Impacket](tool:impacket)'s `psexec.py`, `wmiexec.py`, and `atexec.py`
  each implement one SMB/RPC-based execution variant; `getTGT.py` and
  `getST.py` perform the Kerberos ticket requests that back them.
- [Evil-WinRM](tool:evil-winrm) provides the WinRM remote-shell path.
- [NetExec](tool:netexec) checks credential validity and executes commands
  across many hosts in one pass, which is why it is documented on its own
  page — see [NetExec](netexec.md).

## Safe technical references

Audit which accounts are local administrators on a given host, read-only
— the actual precondition for SMB/RPC-based and WinRM lateral movement:

```powershell class=assessment
Get-LocalGroupMember -Group "Administrators"
```

Confirm whether WinRM is enabled and which group gates access to it:

```powershell class=assessment
Get-Item -Path WSMan:\localhost\Service\Auth\*
Get-LocalGroupMember -Group "Remote Management Users"
```

Review currently scheduled tasks for anything created outside normal
change windows:

```powershell class=defensive
Get-ScheduledTask | Where-Object { $_.Date -gt (Get-Date).AddDays(-7) }
```

## Important parameters

| Mechanism | Precondition | Primary log trail |
|---|---|---|
| SMB/RPC service execution | Local administrator on target | Service-creation event (7045) |
| `atexec`-style scheduled task | Local administrator on target | Scheduled-task creation (4698) |
| WinRM | Administrators or Remote Management Users membership | WinRM/PowerShell Remoting operational logs |

## Common mistakes

- Granting local administrator rights on many hosts to a single service
  or support account, turning one credential compromise into fleet-wide
  lateral movement capability.
- Assuming WinRM is safer than SMB-based execution because it is
  "scriptable" rather than binary-drop-based; its authentication and
  authorization preconditions carry the same risk if misconfigured.
- Overlooking that `atexec`-style execution leaves no service-creation
  event, so detection built only around event 7045 will miss it.

## Detection opportunities

- Event 7045 (new service installed) on a host where that is unusual,
  especially with a short-lived or randomly named service, is the classic
  SMB/RPC execution signal.
- Event 4698 (scheduled task created) correlated with a remote logon
  shortly before it is the `atexec` equivalent.
- WinRM operational log entries for a session originating from an
  unfamiliar source host or account are the WinRM signal.
- A single account authenticating to many distinct hosts in a short
  window is the general lateral-movement pattern, regardless of which
  specific mechanism is used.

The relevant ATT&CK techniques are Remote Services: SMB/Windows Admin
Shares (T1021.002) and Windows Remote Management (T1021.006), and Lateral
Tool Transfer (T1570) for any binary staged as part of the move.

## Mitigation

- Apply least privilege for local administrator group membership; avoid
  one account holding admin rights across many hosts.
- Enable and centrally collect event 7045, 4698, and WinRM operational
  logs so cross-host correlation is possible.
- Use Local Administrator Password Solution ([LAPS](managed-accounts-and-laps.md))
  so a single local administrator credential is not shared across the
  fleet.
- Apply network segmentation so that lateral movement between
  security tiers requires crossing a monitored boundary.
