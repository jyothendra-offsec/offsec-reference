---
title: Installer policy, autoruns, registry credentials and scheduled tasks
description: Registry settings and scheduled tasks that hand a low-privileged user a more privileged context — the AlwaysInstallElevated policy, writable autorun programs, credentials stored in Winlogon and application settings, and SYSTEM tasks that run writable files — with the source notes' registry syntax corrected, audit commands, detection and fixes.
class: sensitive
status: unverified
origin: privilege-escalation/windows-privesc.md §5, §8
related:
  - windows-security/index
  - windows-security/enumeration
  - windows-security/services
  - credentials/credential-hunting
  - credentials/windows-credential-stores
references:
  - ms-always-install-elevated
  - ms-msiexec
  - ms-reg-query
  - ms-run-keys
  - ms-sysinternals-autoruns
  - ms-autologon
  - ms-sysinternals-autologon
  - ms-cmdkey
  - ms-netsh-wlan
  - ms-schtasks
  - ms-get-scheduledtask
  - ms-event-4698
  - ms-event-4702
  - ms-icacls
  - attack-t1548
  - attack-t1547-001
  - attack-t1552-002
  - attack-t1053-005
---

## Overview

Some escalation paths on Windows are not in the service configuration but
in policy and scheduling. The **AlwaysInstallElevated** policy lets any user
install Windows Installer packages with SYSTEM rights. **Autorun** entries
and **scheduled tasks** run programs on someone else's behalf; if the program
file is writable, its next run is the attacker's. And the registry is a
common place for **stored credentials**, from automatic logon to saved
application sessions.

The notes cover this in OSCP 7.8 and 7.12, OSEP 7.5 and sections 5, 6, 8
and 12 of the earlier Windows file.

## Purpose

- Check whether the installer policy is enabled and understand why both
  values matter.
- Find autorun entries and scheduled tasks whose programs or scripts a
  low-privileged user can modify.
- Find credentials stored in the registry and in Windows settings, so they
  can be removed.

## Technical explanation

### AlwaysInstallElevated

The Group Policy setting "Always install with elevated privileges" exists in
both Computer Configuration and User Configuration. It writes a DWORD named
`AlwaysInstallElevated` under
`SOFTWARE\Policies\Microsoft\Windows\Installer` in `HKLM` and `HKCU`. When
both are 1, Windows Installer performs every installation with SYSTEM
privileges, whoever starts it. Microsoft's documentation describes the
setting as equivalent to granting full administrative rights and advises
against it. An installation package can run custom actions, so any user can
build or obtain an MSI that runs a command as SYSTEM. Setting only one of
the two values has no effect.

Corrections to the notes:

- OSCP 7.12.1 queries
  `HKLM\SOFTWARE\Policies\Microsoft\Windows\Installer\AlwaysInstallElevated`,
  treating the value as a key. `reg query` then reports that the key does not
  exist even when the policy is set. The value is read with
  `reg query <key> /v AlwaysInstallElevated`. OSEP 7.5.1 gives both forms;
  only the `/v` form works.
- `msiexec /quiet /qn /i <package>` passes two options that mean the same
  thing (no user interface). One is enough.

The notes' exploitation steps (an MSI built with `msfvenom` that opens a
reverse shell or adds an administrator, and the Metasploit module for the
same, OSEP 7.5.2 to 7.5.4) are not reproduced.

### Autorun entries

Programs listed under `Run` and `RunOnce` in
`HKLM\Software\Microsoft\Windows\CurrentVersion` start whenever any user
logs on, in that user's context; the `HKCU` equivalents start for one user.
They do not run as SYSTEM. The risk the earlier file points to is a
`HKLM` entry whose program file ordinary users can modify: the next
administrator to log on runs the modified program with their own token.
Startup folders, services, scheduled tasks, Winlogon values and dozens of
other locations behave the same way; Sysinternals [Autoruns](tool:autoruns)
lists all of them with their signatures.

### Credentials stored in the registry and settings

Sections 6 and 12 of the earlier file list several places Windows and common
tools keep credentials. File-based locations, unattended-setup files and
PowerShell history are on
[Credential hunting](../credentials/credential-hunting.md); Credential
Manager and DPAPI are on
[Windows credential stores](../credentials/windows-credential-stores.md).

- **Automatic logon.** When automatic logon is configured through the
  registry, the password is stored in plain text as `DefaultPassword` under
  `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon`, next to
  `AutoAdminLogon`, `DefaultUserName` and `DefaultDomainName`. Any user can
  read that key. Sysinternals Autologon configures the same feature but
  stores the password as an LSA secret instead.
- **Registry-wide searches.** `reg query HKLM /f password /t REG_SZ /s` finds
  string values whose name or data contains "password". It is slow and
  noisy, and most results are configuration names, not secrets.
- **Application sessions.** PuTTY keeps saved sessions under
  `HKCU\Software\SimonTatham\PuTTY\Sessions`. It does not save login
  passwords, but it can store a proxy password in plain text, and the session
  list shows which hosts the user connects to. Other clients, such as
  WinSCP, store obfuscated passwords that can be recovered.
- **Wi-Fi profiles.** `netsh wlan show profiles` lists saved wireless
  networks; an administrator can display a profile's key in clear text.
- **Saved credentials for `runas`.** `cmdkey /list` shows credentials saved
  in Credential Manager. If one belongs to an administrator, `runas /savecred`
  can start a program as that user without knowing the password.
- **`Get-WebCredential`**, listed in the earlier file, is not a Windows
  cmdlet. `vaultcmd /list` and `vaultcmd /listcreds:<vault>` are the
  built-in way to list Credential Manager vaults and their entries.

### Scheduled tasks

OSCP 7.8 and section 8 of the earlier file: a task that runs as SYSTEM, or
as an administrator with highest privileges, is only as safe as the files
its action uses. The task definition is protected, but the program or script
it starts often lives in a directory with a weaker ACL. Two details the
notes leave out:

- When a task runs `powershell.exe`, `cmd.exe`, `wscript.exe` or
  `python.exe`, the interesting file is the **script in the arguments**, not
  the interpreter.
- A low-privileged user sees only the tasks whose definitions they are
  allowed to read. Tasks under `\Microsoft\Windows\` are mostly Microsoft's
  and rarely writable; third-party tasks at the root of the library are the
  usual findings.

`schtasks /query /fo LIST /v` prints each task's "Task To Run", "Run As
User" and schedule; `Get-ScheduledTask` returns the same as objects with
`Actions` and `Principal`.

## Relevant tools

- [AccessChk](tool:accesschk) and [icacls](tool:icacls) for the ACLs of the
  files tasks and autoruns use.
- [Autoruns](tool:autoruns) for every automatic start location at once.
- [PowerUp](tool:powerup): `Get-RegistryAlwaysInstallElevated`,
  `Get-RegistryAutoLogon`, `Get-ModifiableRegistryAutoRun` and
  `Get-ModifiableScheduledTaskFile` are its read-only checks for this page.
- [winPEAS](tool:winpeas), [SharpUp](tool:sharpup) and
  [PrivescCheck](tool:privesccheck) run the same checks.

## Safe technical references

The installer policy in both hives. The policy is active only if both
report `0x1`:

```cmd class=assessment
reg query HKLM\SOFTWARE\Policies\Microsoft\Windows\Installer /v AlwaysInstallElevated
reg query HKCU\SOFTWARE\Policies\Microsoft\Windows\Installer /v AlwaysInstallElevated
```

Machine-wide autorun entries:

```cmd class=assessment
reg query HKLM\Software\Microsoft\Windows\CurrentVersion\Run
reg query HKLM\Software\Microsoft\Windows\CurrentVersion\RunOnce
```

Whether automatic logon is configured and a plain-text password is stored,
without printing it:

```powershell class=defensive
$w = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon'
[pscustomobject]@{ AutoAdminLogon = $w.AutoAdminLogon; DefaultUserName = $w.DefaultUserName; PlainTextPasswordStored = [bool]($w.PSObject.Properties.Name -contains 'DefaultPassword') }
```

Saved PuTTY sessions and their target hosts:

```powershell class=assessment
Get-ChildItem 'HKCU:\Software\SimonTatham\PuTTY\Sessions' -ErrorAction SilentlyContinue | ForEach-Object { [pscustomobject]@{ Session = $_.PSChildName; HostName = $_.GetValue('HostName') } }
```

Saved Credential Manager targets and wireless profiles (names only):

```cmd class=assessment
cmdkey /list
netsh wlan show profiles
```

Every readable scheduled task, verbose:

```cmd class=assessment
schtasks /query /fo LIST /v
```

Tasks that run as SYSTEM or with highest privileges, with the program and
arguments they start:

```powershell class=assessment
Get-ScheduledTask | Where-Object { $_.Principal.UserId -eq 'SYSTEM' -or $_.Principal.RunLevel -eq 'Highest' } | ForEach-Object { $t = $_; $t.Actions | Where-Object Execute | ForEach-Object { [pscustomobject]@{ Task = $t.TaskPath + $t.TaskName; RunAs = $t.Principal.UserId; Execute = $_.Execute; Arguments = $_.Arguments } } }
```

Then the ACL of the file a task or autorun uses:

```cmd class=assessment
icacls "C:\Scripts\nightly-backup.ps1"
```

## Important parameters

| Item | Meaning |
|---|---|
| `reg query <key> /v <value>` | Reads one value; without `/v` the last path element is treated as a key |
| `reg query <key> /f <text> /t REG_SZ /s` | Searches string values for text, recursively |
| `msiexec /i`, `/qn`, `/quiet` | Install; no user interface; quiet mode (same effect as `/qn`) |
| `AutoAdminLogon`, `DefaultPassword` | Winlogon values for automatic logon; the second is plain text |
| `schtasks /query /fo LIST /v` | All readable tasks, all fields, one block per task |
| `Principal.UserId`, `Principal.RunLevel` | The account a task runs as; `Highest` means elevated if the account is an administrator |

## Common mistakes

- Querying `AlwaysInstallElevated` as a key instead of a value, and
  concluding the policy is off.
- Treating one of the two policy values as enough.
- Expecting `HKLM\...\Run` entries to run as SYSTEM.
- Checking the ACL of `powershell.exe` instead of the script a task passes
  to it.
- Concluding from a short task list that no privileged tasks exist.
- Reading `DefaultPassword` into reports or tickets; record that it exists
  and have it removed.

## Detection opportunities

- **Installer abuse.** `msiexec.exe` running as SYSTEM and starting
  `cmd.exe`, `powershell.exe` or other unexpected child processes; MSI
  packages installed from user-writable directories (Application log
  events from the `MsiInstaller` source); changes to the
  `AlwaysInstallElevated` values (Sysmon event 13).
- **Autorun changes.** New or modified `Run` and `RunOnce` values, and
  modification of the files they reference. Autoruns can compare snapshots
  over time.
- **Task changes.** Security events 4698 (task created) and 4702 (task
  updated), Task Scheduler Operational log events, and writes to the
  programs and scripts that existing SYSTEM tasks run.
- **Credential access.** Reads of the Winlogon key are too common to alert
  on, but `netsh wlan show profile ... key=clear` and registry-wide
  password searches in process command lines are distinctive.

ATT&CK covers these as Abuse Elevation Control Mechanism (T1548),
Registry Run Keys / Startup Folder (T1547.001), Credentials in Registry
(T1552.002) and Scheduled Task (T1053.005).

## Mitigation

- Leave "Always install with elevated privileges" disabled in both Computer
  and User Configuration, and use a software deployment system for
  installations that need administrative rights.
- Keep programs and scripts referenced by autoruns and privileged tasks in
  directories ordinary users cannot write, such as `C:\Program Files` or a
  dedicated folder with an explicit ACL.
- Do not store automatic-logon passwords in plain text. If automatic logon is
  required, configure it with Sysinternals Autologon, which stores the
  password as an LSA secret, and use an account with no other rights.
- Remove saved credentials and stale Wi-Fi profiles from shared systems, and
  prefer clients that integrate with Credential Manager or a password
  manager over plain or obfuscated registry storage.
- Review third-party scheduled tasks during software onboarding.
