---
title: User Account Control
description: How User Account Control splits an administrator's logon into a filtered and a full token, why Microsoft does not treat it as a security boundary, how the auto-elevation bypasses in the source notes work in principle, and the read-only checks, detection and settings that matter.
class: sensitive
status: unverified
origin: privilege-escalation/windows-privesc.md §8
related:
  - windows-security/index
  - windows-security/privileges-and-tokens
  - windows-security/enumeration
  - defense-evasion/security-control-bypass
  - credentials/ntlm
references:
  - ms-uac
  - ms-uac-settings
  - ms-uac-remote-restrictions
  - msrc-servicing-criteria
  - repo-uacme
  - repo-eventviewer-uacbypass
  - attack-t1548-002
---

## Overview

When a member of the local Administrators group logs on, Windows creates two
access tokens: a *filtered* token with the administrative groups marked
deny-only and most privileges removed, and the *full* token. Programs start
with the filtered token at Medium integrity. Only when a program asks for
elevation, and the user consents, does Windows start it with the full token
at High integrity. That is User Account Control (UAC).

A "UAC bypass" is a way for a process that already runs as an
administrator, at Medium integrity, to start a High-integrity process
without the consent prompt. It does not turn a standard user into an
administrator. Microsoft's
[servicing criteria](https://www.microsoft.com/en-us/msrc/windows-security-servicing-criteria)
state that UAC is not a security boundary, so these bypasses are generally
not fixed as vulnerabilities.

The OSEP notes (8.6) list four bypasses: a CMSTP script, an "improved"
fodhelper script, an Event Viewer deserialisation script and a manual
`ms-settings` registry change followed by `ComputerDefaults.exe`, plus an
obfuscated loader that downloads and runs a script. The earlier Windows file
(§8) lists fodhelper with the same registry key. This page explains the
mechanisms and how to see and stop them; the scripts and registry commands
are not reproduced.

## Purpose

- Tell whether the current process runs filtered (Medium) or elevated (High).
- Read the UAC settings that decide whether bypasses and remote
  administration work.
- Recognise auto-elevation abuse in logs and process trees.
- Choose settings that make the bypasses irrelevant.

## Technical explanation

### Split tokens and integrity levels

`whoami /groups` lists a "Mandatory Label" entry. `Medium Mandatory Level`
means a filtered token; `High Mandatory Level` means the full token. An
administrator at Medium integrity holds the same account and password as at
High integrity; only the token differs. That is why the bypasses matter in
practice: a payload started by an administrator's mail client or browser
runs at Medium integrity, and a bypass lifts it to High without a prompt.

### Auto-elevation

Some Microsoft-signed programs in `C:\Windows\System32` carry
`autoElevate=true` in their manifest. Under the default setting ("Notify me
only when apps try to make changes to my computer"), Windows starts them
elevated without a prompt when an administrator runs them. Most bypasses
make one of those programs do something on the caller's behalf:

- **Per-user registry lookups.** `fodhelper.exe` and `ComputerDefaults.exe`
  look up how to open the `ms-settings` protocol. Windows checks
  `HKCU\Software\Classes` before `HKLM\Software\Classes`, and a user can
  write to `HKCU` without elevation. A command placed under
  `HKCU\Software\Classes\ms-settings\Shell\Open\command` (with an empty
  `DelegateExecute` value) is therefore started by the elevated program.
  `eventvwr.exe` and `sdclt.exe` had similar lookups through other keys.
- **Installers that run commands.** The CMSTP technique has `cmstp.exe`,
  the Connection Manager Profile Installer, install a profile from an INF
  file whose pre-setup section names a command. The installation runs
  elevated, so the command does too.
- **Unsafe deserialisation.** The Event Viewer technique writes a crafted
  file to the user's Event Viewer "recent views" folder. The elevated
  `mmc.exe` that Event Viewer starts deserialises it with .NET's
  BinaryFormatter, which runs the embedded command.

The [UACME](https://github.com/hfiref0x/UACME) project catalogues dozens of
these methods with the Windows builds that fixed each one, and is the best
reference for which methods still work on a given build.

### The settings that decide

| Registry value under `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System` | Meaning |
|---|---|
| `EnableLUA` | 1: UAC on. 0: UAC off; every administrator process runs with the full token. |
| `ConsentPromptBehaviorAdmin` | 2: always prompt on the secure desktop ("Always notify"). 5: the default, prompt for non-Windows binaries only; auto-elevation works. 0: elevate without prompting. |
| `PromptOnSecureDesktop` | 1: the prompt appears on the secure desktop, which other processes cannot drive. |
| `FilterAdministratorToken` | 1: the built-in Administrator (RID 500) also gets a filtered token ("Admin Approval Mode"). |
| `LocalAccountTokenFilterPolicy` | 1: remote logons by *local* administrator accounts receive the full token; remote administration (and pass-the-hash) with local accounts works. 0 or absent: they receive a filtered token. |

"Always notify" (2) stops auto-elevation: every elevation, including that
of Windows binaries, needs consent on the secure desktop. Most public
bypasses then fail, although Microsoft still does not service bypasses as
vulnerabilities.

### Remote UAC

UAC also filters network logons. A *local* administrator account (other
than RID 500 when `FilterAdministratorToken` is 0) that logs on over SMB,
WMI or WinRM receives a filtered token unless
`LocalAccountTokenFilterPolicy` is 1. Domain accounts in the local
Administrators group are not filtered this way. This is why
pass-the-hash with a local account other than RID 500 usually fails, and why
an attacker who has administrator rights may set that value; see
[NTLM](../credentials/ntlm.md).

## Relevant tools

- `whoami /groups` and `reg query` for the checks below.
- [Sysmon](tool:sysmon) for registry and process-creation events.
- [UACME](https://github.com/hfiref0x/UACME), a research catalogue of
  bypass methods and the builds that fixed them.

## Safe technical references

Integrity level of the current process:

```cmd class=assessment
whoami /groups | findstr /i "Mandatory"
```

UAC policy values (any that are missing use the default):

```cmd class=assessment
reg query HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System /v EnableLUA
reg query HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System /v ConsentPromptBehaviorAdmin
reg query HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System /v FilterAdministratorToken
reg query HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System /v LocalAccountTokenFilterPolicy
```

The same values in PowerShell:

```powershell class=assessment
Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' | Select-Object EnableLUA, ConsentPromptBehaviorAdmin, PromptOnSecureDesktop, FilterAdministratorToken, LocalAccountTokenFilterPolicy
```

Per-user protocol handlers that shadow the machine ones, which is where the
registry-based bypasses write:

```powershell class=defensive
Get-ChildItem -Path 'HKCU:\Software\Classes\ms-settings', 'HKCU:\Software\Classes\mscfile', 'HKCU:\Software\Classes\exefile' -ErrorAction SilentlyContinue
```

## Important parameters

| Setting | Secure value | Why |
|---|---|---|
| `ConsentPromptBehaviorAdmin` | 2 (Always notify) | Stops silent auto-elevation |
| `PromptOnSecureDesktop` | 1 | Prompts cannot be driven by other processes |
| `LocalAccountTokenFilterPolicy` | 0 or absent | Local accounts cannot administer remotely |
| `FilterAdministratorToken` | 1 | The built-in Administrator is filtered too |

## Common mistakes

- Treating a UAC bypass as privilege escalation from a standard user. It
  needs an account that is already an administrator.
- Reading `EnableLUA` alone. With `ConsentPromptBehaviorAdmin` at 0 there is
  no prompt either, although UAC is "on".
- Expecting a bypass from one Windows build to work on another. Many were
  fixed silently; check UACME's notes for the build.
- Confusing remote UAC with the firewall when local-account remote
  administration fails.

## Detection opportunities

- **Registry:** writes under `HKCU\Software\Classes\ms-settings\Shell\Open\command`,
  `HKCU\Software\Classes\mscfile\shell\open\command` and similar keys,
  especially a `DelegateExecute` value created empty (Sysmon events 12 and 13).
- **Process trees:** `fodhelper.exe`, `ComputerDefaults.exe`, `eventvwr.exe`,
  `sdclt.exe` or `cmstp.exe` starting `cmd.exe`, `powershell.exe` or an
  unknown binary at High integrity (Sysmon event 1, Security event 4688 with
  command-line auditing).
- **Files:** new files in
  `%LOCALAPPDATA%\Microsoft\Event Viewer\RecentViews`, and INF files
  passed to `cmstp.exe`.
- **Script content:** PowerShell script block logging (event 4104) records
  the decoded bypass scripts, including the obfuscated loader in the notes.
- **Configuration drift:** `LocalAccountTokenFilterPolicy` set to 1 or
  `ConsentPromptBehaviorAdmin` lowered.

## Mitigation

- Do not give daily-use accounts local administrator rights; use separate
  administrative accounts and [LAPS](../active-directory/managed-accounts-and-laps.md)
  for local ones.
- Set UAC to "Always notify" where administrators work interactively.
- Keep `LocalAccountTokenFilterPolicy` at 0 and deny network logon for
  local accounts by Group Policy.
- Use application control (App Control for Business or AppLocker) so that
  the programs the bypasses launch are not allowed to run.
- Collect Sysmon or EDR registry and process telemetry for the keys and
  binaries above.
