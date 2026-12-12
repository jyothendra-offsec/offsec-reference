---
title: Windows local enumeration
description: Read-only checks that describe a Windows host from the inside — identity, privileges, groups, operating system build and patch level, network listeners, installed software, processes, services and scheduled tasks — with the source notes' command errors corrected and the telemetry that enumeration leaves behind.
class: assessment
status: unverified
origin: privilege-escalation/windows-privesc.md §2
related:
  - windows-security/index
  - windows-security/privileges-and-tokens
  - windows-security/services
  - windows-security/registry-and-scheduled-tasks
  - windows-security/assessment-tools
  - credentials/credential-hunting
  - information-gathering/network-scanning
references:
  - ms-whoami
  - ms-get-localuser
  - ms-get-localgroupmember
  - ms-systeminfo
  - ms-get-hotfix
  - ms-netstat
  - ms-get-nettcpconnection
  - ms-tasklist
  - ms-get-ciminstance
  - ms-get-scheduledtask
  - ms-query-user
  - ms-win32-product
  - ms-wmic-removal
  - ms-event-4688
  - ms-ps-logging
  - attack-t1033
  - attack-t1082
  - attack-t1087-001
  - attack-t1069-001
  - attack-t1049
  - attack-t1057
  - attack-t1007
  - attack-t1518
---

## Overview

Local enumeration answers four questions about a Windows host: who am I,
what can this account do, what is the system running, and what is reachable
only from here. Everything on this page reads state and changes nothing. The
same commands serve an administrator auditing a server and a tester who has
just been given, or has obtained, a low-privileged session in an authorised
engagement. The notes cover this in OSCP 7.1 and 7.9 and OSEP 7.1, which
share one command table, and in section 2 of the earlier Windows file.

## Purpose

- Record the account's identity, groups, integrity level and privileges.
- Pin down the operating system build and update level precisely enough to
  match it against advisories.
- List listening services, including those bound only to loopback.
- List installed software, running processes, services and scheduled tasks,
  so that the configuration checks on the other pages have something to work
  on.

## Technical explanation

### Identity, groups and privileges

`whoami /all` prints the user name and SID, every group in the access token
(including the **Mandatory Label** entry that gives the integrity level) and
the token's privileges. `whoami /priv` prints only the privileges and
`whoami /groups` only the groups.

Two points the notes make in passing deserve emphasis:

- The privilege list shows privileges that are present in the token. A
  privilege marked *Disabled* is still held; a process can enable it for
  itself. A privilege not listed cannot be added by the process (see
  [Privileges and tokens](privileges-and-tokens.md)).
- An administrator running an unelevated shell holds a *filtered* token at
  Medium integrity. The Administrators group appears as "Group used for deny
  only" until the process is elevated (see
  [User Account Control](user-account-control.md)).

### Local users and groups

`Get-LocalUser`, `Get-LocalGroup` and `Get-LocalGroupMember` come from the
`Microsoft.PowerShell.LocalAccounts` module; `net user` and
`net localgroup` give the same information in `cmd.exe`. The notes' table
writes `Get-LocalGroupMember -GroupName <name>`. The cmdlet has no
`-GroupName` parameter: the group is given with `-Group` (or `-Name` or
`-SID`), or positionally. `net user <name>` shows one account's group
memberships, last logon and password policy fields, which is the quickest
way to see whether a user is in **Remote Desktop Users**, **Remote Management
Users** or **Backup Operators**.

### Operating system, build and updates

`systeminfo` prints the edition, version, build, architecture, domain, boot
time and a list of installed hotfixes. `Get-HotFix` lists the same updates
from the `Win32_QuickFixEngineering` class.

The notes and the earlier file use `wmic qfe` for the same list. WMIC has
been deprecated since 2021. Microsoft disabled it by default in Windows 11
23H2 and 24H2, removes it on upgrade to 25H2, and has since withdrawn it as
an optional feature. Scripts that depend on it fail on current builds;
`Get-CimInstance` and `Get-HotFix` replace it.

An update list is a weak indicator of patch level: cumulative updates
supersede one another and not every update is recorded in
`Win32_QuickFixEngineering`. The build number and its update revision (UBR)
identify the patch level exactly. Both are in
`HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion` (`CurrentBuild` and
`UBR`); `ver` in `cmd.exe` prints them as `10.0.<build>.<UBR>`. Compare that
string with the "OS Build" numbers in Microsoft's update history for the
release. The `ProductName` value in the same key still reads "Windows 10" on
Windows 11; a build number of 22000 or higher is the reliable sign of
Windows 11.

### Network configuration and listening services

`ipconfig /all`, `route print` and `netstat -ano` show addresses, routes and
connections; `Get-NetTCPConnection -State Listen` gives the listeners as
objects with an `OwningProcess` field.

OSCP 7.9 explains how to read the local address of a listener. Two
corrections:

- **`0.0.0.0` and `[::]`** mean the service accepts connections on every
  interface, IPv4 and IPv6 respectively. Whether anyone can reach it still
  depends on the firewall.
- **A specific address such as `192.168.1.9`** means the service is bound to
  that one interface. Anyone who can route to that address can connect; it is
  not "local network only". Only `127.0.0.1` and `[::1]` restrict a listener
  to the host itself.

Services bound to loopback are worth listing because they are often
administrative interfaces (databases, management consoles, debug ports) that
were never meant to be exposed and so were never hardened. From outside they
need a port forward, covered in
[Tunneling and pivoting](../tunneling-and-pivoting/index.md).

The sample `netstat -ano` output in OSCP 7.9.1 is not real Windows output:
its column headings differ, every PID is shown as `-` and a UDP row carries a
state. Real `netstat -ano` output has the columns Proto, Local Address,
Foreign Address, State and PID, a numeric PID on every row and no state for
UDP. It is not reproduced here.

### Installed software

Installed programs register under the `Uninstall` keys. On 64-bit Windows,
64-bit programs use `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall`
and 32-bit programs use the `WOW6432Node` copy of the same path, which is
what the notes' two commands read. Per-user installations, common for
browsers and developer tools, register under the same path in
`HKCU`, which the notes miss. On 32-bit Windows there is no `WOW6432Node`.

Avoid `Get-CimInstance Win32_Product` for this. Querying that class makes
Windows Installer check the consistency of every MSI-installed product, which
is slow and can start repairs.

Third-party software outside `Program Files`, or with an old version number,
is the usual source of findings on the [Services](services.md) page.

### Processes, services and scheduled tasks

`Get-Process` and `tasklist /v` list processes. The `Path` property is empty
for processes the current user cannot open, which for a low-privileged user
means most processes running as other accounts. `tasklist /svc` shows which
services run in each process.

The notes list service accounts with
`Get-WmiObject -Class Win32_Service`. `Get-WmiObject` exists only in Windows
PowerShell 5.1; it was removed from PowerShell 6 and later. `Get-CimInstance`
works in both and returns the same class.

`Get-ScheduledTask` and `schtasks /query /fo LIST /v` list scheduled tasks.
An unprivileged user sees only the tasks whose security descriptor lets them
read the definition, so an empty or short list does not mean there are no
privileged tasks.

### Sessions, drives and environment

`query user` (also `quser`) and `qwinsta` show who is logged on. They are
present on Pro, Enterprise and Server editions but not on Home.
`Get-PSDrive -PSProvider FileSystem` shows local volumes and drives mapped
in the current session; drives mapped by other users do not appear. `set`
in `cmd.exe` and `Get-ChildItem Env:` in PowerShell list environment
variables, including `PATH`, which matters for
[DLL search order hijacking](services.md#dll-search-order-hijacking).
`$PSVersionTable` shows the PowerShell version and edition.

## Relevant tools

Built-in commands answer every question on this page. The scripted checkers
in [Assessment tools](assessment-tools.md) run the same queries and many
more:

- [winPEAS](tool:winpeas) and [Seatbelt](tool:seatbelt) gather host
  information in one run.
- [PrivescCheck](tool:privesccheck) and [SharpUp](tool:sharpup) focus on
  misconfigurations that allow privilege escalation.
- [AccessChk](tool:accesschk) answers "which of these objects can this user
  write to?" for files, registry keys and services.

## Safe technical references

Identity, groups and privileges:

```cmd class=assessment
whoami /all
```

```cmd class=assessment
net user %USERNAME%
```

Local groups and their members. Note `-Group`, not `-GroupName`:

```powershell class=assessment
Get-LocalGroup
Get-LocalGroupMember -Group 'Administrators'
```

Exact build and update revision, then the recorded hotfixes:

```powershell class=assessment
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' | Select-Object ProductName, DisplayVersion, CurrentBuild, UBR
Get-HotFix | Sort-Object InstalledOn | Select-Object HotFixID, Description, InstalledOn
```

Listening TCP ports with the process that owns each one:

```powershell class=assessment
Get-NetTCPConnection -State Listen | Select-Object LocalAddress, LocalPort, OwningProcess, @{n='Process';e={(Get-Process -Id $_.OwningProcess).ProcessName}} | Sort-Object LocalPort
```

The same in `cmd.exe`, then the process and services behind one PID:

```cmd class=assessment
netstat -ano | findstr LISTENING
tasklist /svc /fi "PID eq 1234"
```

Installed software from all three `Uninstall` locations:

```powershell class=assessment
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue | Where-Object DisplayName | Select-Object DisplayName, DisplayVersion, Publisher, InstallLocation | Sort-Object DisplayName
```

Services with their account and command line:

```powershell class=assessment
Get-CimInstance -ClassName Win32_Service | Select-Object Name, State, StartMode, StartName, PathName | Sort-Object Name
```

Scheduled tasks and the account each runs as:

```powershell class=assessment
Get-ScheduledTask | Select-Object TaskPath, TaskName, State, @{n='RunAs';e={$_.Principal.UserId}}
```

Logged-on sessions and environment:

```cmd class=assessment
query user
set
```

## Important parameters

| Command | Parameter | Meaning |
|---|---|---|
| `whoami` | `/all`, `/priv`, `/groups` | Everything; privileges only; groups and integrity label only |
| `Get-LocalGroupMember` | `-Group <name>` | The group to list. There is no `-GroupName` |
| `netstat` | `-a -n -o` | All connections and listeners, numeric addresses, owning PID |
| `Get-NetTCPConnection` | `-State Listen` | Listeners only |
| `tasklist` | `/svc`, `/v`, `/fi` | Services per process; verbose; filter such as `"PID eq 1234"` |
| `Get-CimInstance` | `-ClassName Win32_Service` | Service name, state, start mode, account and command line |
| `schtasks` | `/query /fo LIST /v` | Every readable task with all fields, one block per task |

## Common mistakes

- Using `-GroupName` with `Get-LocalGroupMember`; the parameter is `-Group`.
- Running `Get-WmiObject` in PowerShell 7, or `wmic` on current Windows 11
  builds; use `Get-CimInstance`.
- Judging patch level from the hotfix list instead of the build and UBR.
- Reading a listener on a specific interface address as private to the local
  network.
- Reading only the HKLM `Uninstall` keys and missing per-user software, or
  querying `Win32_Product`.
- Treating an empty scheduled-task list from a low-privileged account as
  proof that no privileged tasks exist.
- Treating a privilege shown as *Disabled* as absent.

## Detection opportunities

Each command here is ordinary on its own; the signal is the burst. A service
account or web server worker (`w3wp.exe`, `sqlservr.exe`, `java.exe`)
starting `whoami`, `net`, `systeminfo`, `tasklist`, `netstat` and `quser`
within a minute is a well-known post-compromise pattern.

- **Process creation with command lines.** Security event 4688 with
  "Include command line in process creation events" enabled, or Sysmon
  event 1. Alert on discovery commands whose parent is a server process.
- **PowerShell script block logging** (event 4104) records the
  `Get-LocalGroupMember`, `Get-CimInstance` and registry queries above,
  including those run by scripted checkers.
- **Scripted checkers** produce hundreds of registry and file reads in
  seconds; EDR products and Sysmon registry events show the volume.

The relevant ATT&CK techniques are System Owner/User Discovery (T1033),
System Information Discovery (T1082), Local Account and Local Groups
discovery (T1087.001, T1069.001), System Network Connections Discovery
(T1049), Process Discovery (T1057), System Service Discovery (T1007) and
Software Discovery (T1518).

## Mitigation

Enumeration cannot be prevented by an account that is allowed to log on; the
defence is to make what it finds uninteresting and to see it happening.

- Run services under dedicated low-privileged or virtual accounts, so a
  compromised service yields a token with little to enumerate.
- Keep software inventoried and current, and remove what is not needed; the
  installed-software list is the attacker's shopping list.
- Bind administrative interfaces to loopback only when a local client needs
  them, and protect them with authentication regardless.
- Enable command-line process auditing and PowerShell script block logging,
  and forward them to central collection.
- Replace WMIC in administrative scripts before it disappears.
