---
title: Security control bypass
description: How AppLocker and Constrained Language Mode, AMSI, Microsoft Defender, LSA protection (PPL), the Windows firewall and RDP Restricted Admin are bypassed or switched off in the source notes — read-only checks of each control, the events every bypass produces, and how to harden the controls themselves.
class: sensitive
status: unverified
related:
  - defense-evasion/index
  - defense-evasion/antivirus-and-edr
  - initial-access/script-and-shortcut-files
  - windows-security/user-account-control
  - windows-security/remote-access
  - credentials/windows-credential-stores
  - active-directory/pass-the-hash
references:
  - attack-t1562-001
  - attack-t1562-004
  - attack-t1218
  - attack-t1218-004
  - attack-t1112
  - ms-applocker
  - ms-get-applockerpolicy
  - ms-app-control
  - ms-appcontrol-bypass-list
  - ms-citool
  - ms-ps-language-modes
  - ms-amsi
  - ms-ps-logging
  - ms-tamper-protection
  - ms-defender-events
  - ms-lsa-protection
  - ms-credential-guard
  - ms-firewall
  - ms-event-4950
  - ms-remote-credential-guard
  - lolbas
---

## Overview

The OSEP notes switch off or step around the Windows controls that stand
between a foothold and further activity: application allowlisting and
PowerShell's Constrained Language Mode, AMSI script scanning, Microsoft
Defender, LSA protection, the host firewall, and the RDP setting that blocks
pass-the-hash logons. Each bypass depends on a specific gap or on
administrator rights, and each one leaves evidence. This page explains them as
concepts and shows how to verify each control's state.

## Purpose

- Understand what each control enforces and the gap each bypass uses.
- Check the state of every control without changing it.
- Detect tampering and close the gaps.

## Technical explanation

### AppLocker and Constrained Language Mode

AppLocker restricts which executables, scripts, installers and packaged apps
users can run. When AppLocker (or App Control for Business) enforces script
rules, PowerShell starts in Constrained Language Mode (CLM), which blocks
arbitrary .NET types, COM objects and `Add-Type`, the features most offensive
PowerShell needs.

The source lists two bypass tools. FullBypass builds a project with
`MSBuild.exe`, which compiles and runs inline C# tasks; bypass-clm is a
program run through `InstallUtil.exe`. Both are Microsoft-signed .NET
Framework binaries that host a new PowerShell runspace outside CLM. The source
runs them from `C:\Windows\Tasks` or `C:\Windows\Temp`: AppLocker's default
path rules allow everything under `C:\Windows`, including those
user-writable folders.

### AMSI

The Antimalware Scan Interface passes script content to the installed
antivirus after de-obfuscation. Well-known PowerShell bypasses change an
internal field of the `AmsiUtils` class through .NET reflection so that the
current session believes AMSI failed to initialise and stops scanning. The
source gives the original one-liner, lightly and heavily obfuscated versions
(because the original is itself detected), pointers to collections and
generators (Amsi-Bypass-Powershell, amsi.fail, Invoke-Obfuscation), and a
variant said to avoid PowerShell logging. All of them run inside a session
where script-block logging can record them before they take effect, and
Defender detects many as AMSI tampering. Loading obfuscated PowerView after
such a bypass (OSEP 14.4) depends on the same steps.

### Microsoft Defender

With administrator rights the source removes Defender's signature
definitions with `MpCmdRun.exe`, and turns off real-time monitoring, network
inspection and scanning of downloads through `Set-MpPreference`. Tamper
protection blocks these changes on managed devices. Defender logs each
configuration change (event 5007) and real-time protection being disabled
(event 5001), so the change itself is a high-confidence alert.

### LSA protection (PPL)

LSA protection runs `lsass.exe` as a Protected Process Light, so even
administrators cannot open it to read credentials. The source removes the
protection by loading Mimikatz's signed kernel driver (`mimidrv.sys`) and
then dumps credentials. Loading a driver is a high-signal event, and
Credential Guard keeps the most valuable secrets in an isolated environment
where removing PPL does not expose them. See
[Windows credential stores](../credentials/windows-credential-stores.md).

### Host firewall

The source turns off every firewall profile with `netsh advfirewall`. This is
a one-line administrative change that is logged and, in managed environments,
reverted by Group Policy.

### RDP Restricted Admin and pass-the-hash

Restricted Admin mode makes RDP logons use network-logon semantics, so no
reusable credentials are left on the server. Its side effect is that RDP then
accepts an NTLM hash instead of a password. The source enables it by setting
`DisableRestrictedAdmin` to `0` under the LSA registry key, so that it can
connect with a hash ([Pass-the-hash](../active-directory/pass-the-hash.md)).

## Relevant tools

| Tool | Use here |
|---|---|
| [FullBypass](tool:fullbypass), [bypass-clm](tool:bypass-clm) | CLM and AppLocker bypass tools (listed without usage) |
| [Amsi-Bypass-Powershell](tool:amsi-bypass-powershell), [amsi.fail](tool:amsifail), [Invoke-Obfuscation](tool:invoke-obfuscation) | AMSI bypass sources and obfuscation (listed without usage) |
| [Mimikatz](tool:mimikatz) | Driver-based PPL removal in the source (listed without usage) |
| [PowerView](tool:powerview) | Loaded in memory after the bypasses (see Active Directory) |

## Safe technical references

Show the effective AppLocker rules and the PowerShell language mode of the
current session:

```powershell class=defensive
Get-AppLockerPolicy -Effective | Select-Object -ExpandProperty RuleCollections
```

```powershell class=defensive
$ExecutionContext.SessionState.LanguageMode
```

List App Control for Business policies active on Windows 11 22H2 and later:

```powershell class=defensive
CiTool.exe --list-policies
```

Check LSA protection, Restricted Admin and script-block logging settings (a
missing value means the default applies):

```powershell class=defensive
Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\Lsa' -Name RunAsPPL, DisableRestrictedAdmin -ErrorAction SilentlyContinue
```

```powershell class=defensive
Get-ItemProperty -Path 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\PowerShell\ScriptBlockLogging' -ErrorAction SilentlyContinue
```

Show whether each firewall profile is enabled:

```powershell class=defensive
Get-NetFirewallProfile | Select-Object Name, Enabled
```

## Important parameters

| Setting | Values |
|---|---|
| `LanguageMode` | `FullLanguage`, `ConstrainedLanguage`, `RestrictedLanguage`, `NoLanguage` |
| `RunAsPPL` (LSA key) | `1` enabled with UEFI lock, `2` enabled without lock (Windows 11 22H2 and later); missing or `0` disabled |
| `DisableRestrictedAdmin` (LSA key) | `0` allows Restricted Admin logons, and with them hash-based RDP; `1` blocks them. Check the behaviour on the target build rather than assuming a default |
| `EnableScriptBlockLogging` | `1` logs script blocks to Microsoft-Windows-PowerShell/Operational event 4104 |

## Common mistakes

- The source lists language modes as Full, Restricted and No language, and
  omits `ConstrainedLanguage`, which is the mode AppLocker enforces.
- The source checks AMSI by querying `HKLM\Software\Microsoft\AMSI` for an
  on/off value. No such documented switch exists; the `Providers` subkey lists
  registered scanners, and a session's AMSI state cannot be read from the
  registry.
- Treating these steps as reversible without trace. Every one is logged, and
  removing Defender definitions leaves the host unprotected until the next
  update.
- Disabling controls on client systems without written approval and a
  restore plan.

## Detection opportunities

- `MSBuild.exe` or `InstallUtil.exe` started by users, from `C:\Windows\Tasks`,
  `C:\Windows\Temp` or user profiles; AppLocker events 8003/8004 (EXE and
  DLL) and 8006/8007 (scripts) in audit or block mode.
- Event 4104 containing `AmsiUtils`, `amsiInitFailed` or heavy string
  concatenation and backtick obfuscation; Defender AMSI-tampering alerts.
- Defender events 5001, 5007 and 5013; `MpCmdRun.exe -removedefinitions`.
- Driver loads (Sysmon event 6) of `mimidrv.sys` or other unexpected signed
  drivers; service creation (event 7045).
- Firewall changes: Security event 4950 (with the MPSSVC Rule-Level Policy
  Change audit subcategory) and `netsh advfirewall` command lines.
- Registry changes to `DisableRestrictedAdmin` (Sysmon event 13); RDP logons
  (event 4624, logon type 10) with Restricted Admin from unusual sources.

## Mitigation

- Prefer App Control for Business over AppLocker, apply Microsoft's
  recommended block rules (`MSBuild.exe`, `InstallUtil.exe`, `mshta.exe` and
  others), and add exceptions for user-writable folders under `C:\Windows`
  if AppLocker remains.
- Remove PowerShell 2.0, which predates AMSI and CLM.
- Enable script-block logging and forward it centrally.
- Turn on tamper protection; manage Defender and the firewall through policy.
- Enable LSA protection and Credential Guard; enable the vulnerable driver
  block list.
- Leave Restricted Admin off unless it is a deliberate design choice, and
  prefer Remote Credential Guard for protecting RDP credentials.
