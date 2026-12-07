---
title: Windows assessment tools
description: What winPEAS, PowerUp, PrivescCheck, Seatbelt and SharpUp check, how to run each and keep its output, how to read the results, which options in the source notes do not exist, and what the dual-use bundles (PowerCat, PowerSharpPack, PowerView, Powermad) are for.
class: assessment
status: unverified
origin: privilege-escalation/windows-privesc.md §1
related:
  - windows-security/index
  - windows-security/enumeration
  - windows-security/services
  - windows-security/registry-and-scheduled-tasks
  - windows-security/kernel-vulnerabilities
  - active-directory/bloodhound-and-powerview
  - defense-evasion/security-control-bypass
references:
  - peass-ng
  - peass-parsers
  - repo-powersploit-powerup
  - repo-privesccheck
  - repo-seatbelt
  - repo-sharpup
  - repo-powerview
  - repo-powermad
  - repo-powercat
  - repo-powersharppack
  - ms-ps-execution-policies
  - ms-event-4104
  - ms-amsi
  - attack-t1082
---

## Overview

Automated scripts run hundreds of the checks described in this section in a
few minutes and print what looks exploitable. They are a starting point,
not a verdict: each finding must be confirmed by hand with the read-only
commands on the topic pages, and each tool misses things the others find.

The OSCP notes (7.13) describe eight tools. Several of their example
options do not exist in the tools' code:

- **PowerUp** has no `-CheckMissingPatches`, `-UnquotedServicePaths`,
  `-CheckWritableServices`, `-ScheduledTasks`, `-WeakFilePermissions` or
  `-AutoDownloadBinaries` switch. It is dot-sourced, then individual
  functions (`Get-UnquotedService`, `Get-ModifiableServiceFile`,
  `Get-ModifiableScheduledTaskFile` and others) or `Invoke-PrivescAudit`
  (alias `Invoke-AllChecks`) are called. It does not check missing patches.
- **PowerView** has no `-Command` parameter, `Get-NetGroup` takes
  `-Identity` rather than `-GroupName` (the old 2.0 name), and there is no
  `-Delegation` switch; delegation is queried with `-TrustedToAuth` or
  `-AllowDelegation`. See [BloodHound and PowerView](../active-directory/bloodhound-and-powerview.md).
- **Powermad** has no `-Command` parameter and no `Get-DomainAdminGroup`
  function. It manages machine accounts (`New-MachineAccount` and related)
  and AD-integrated DNS records (`New-ADIDNSNode` and related), which is why
  it appears in resource-based constrained delegation and DNS spoofing
  chains rather than in local enumeration.
- **PowerUp's HTML report** is written to `<computer>.<user>.html` in the
  current directory (the function's help text says
  `SYSTEM.username.html`, but the code uses the computer and user names).

## Purpose

- Run a broad local check quickly and keep the output for the report.
- Know what each tool covers, so gaps can be filled by hand.
- Recognise these tools in logs and EDR alerts.

## Technical explanation

### What each tool covers

| Tool | Language | Main checks | Changes the host? |
|---|---|---|---|
| [winPEAS](tool:winpeas) | C# (`.exe`) and PowerShell (`.ps1`) | System and patch info, users and groups, token privileges, services and their permissions, scheduled tasks, autoruns, AlwaysInstallElevated, stored credentials in files, registry and browsers, network, AD CS and domain checks with `domain` | No |
| [PowerUp](tool:powerup) | PowerShell | Service permissions and binaries, unquoted paths, DLL hijack candidates in `%PATH%`, AlwaysInstallElevated, autologon, autoruns, scheduled task files, unattend files, GPP passwords | Its abuse functions (`Invoke-ServiceAbuse`, `Write-ServiceBinary`, `Write-UserAddMSI`) do; the `Get-*` checks do not |
| [PrivescCheck](tool:privesccheck) | PowerShell | Similar coverage to PowerUp with current Windows checks, a risk rating per finding, and TXT, HTML, CSV and XML reports | No |
| [Seatbelt](tool:seatbelt) | C# | Host survey for both attack and defence: security products, audit and PowerShell logging settings, LSA settings, credentials stores, browser data, interesting files, grouped into `system`, `user`, `misc`, `remote` and others | No |
| [SharpUp](tool:sharpup) | C# | A C# port of PowerUp's checks | No |

### Integrity and privilege matter

SharpUp skips its checks when the process is already elevated or the
user is in the local Administrators group, unless `audit` is given. winPEAS and Seatbelt show more with administrator
rights. Run the tools as the user whose escalation paths you are assessing.

### Dual-use bundles in the notes

- **PowerCat** is a PowerShell re-implementation of Netcat: connect,
  listen, relay and transfer files. The notes use it for a reverse shell
  and file transfer; see [Shells](../post-exploitation/shells.md) and
  [File transfer](../post-exploitation/file-transfer.md) for those topics
  as concepts.
- **PowerSharpPack** wraps C# tools (Seatbelt, SharpUp, winPEAS and
  SharpView, but also Rubeus, InternalMonologue, SharpWeb, SharpChromium,
  SharPersist, UrbanBishop, SharpSpray and others) as Base64-embedded
  assemblies loaded into PowerShell by reflection. The notes describe it as
  a way around AMSI, script block logging and Constrained Language Mode.
  Several of its tools extract credentials, inject shellcode or create
  persistence; they are not documented here. The enumeration tools it
  contains are available on their own and are covered above.

## Relevant tools

- [winPEAS](tool:winpeas), [PowerUp](tool:powerup),
  [PrivescCheck](tool:privesccheck), [Seatbelt](tool:seatbelt),
  [SharpUp](tool:sharpup).
- [AccessChk](tool:accesschk) for confirming permission findings by hand.
- [WES-NG](tool:wes-ng) for missing updates; see
  [Kernel and component vulnerabilities](kernel-vulnerabilities.md).

## Safe technical references

Allow scripts for the current PowerShell process only. Execution policy is
a safety setting, not a security boundary; this does not change the
machine's policy:

```powershell class=assessment
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

winPEAS, all default checks, saving to `out.txt` in the current directory
instead of printing:

```cmd class=assessment
winPEASx64.exe log
```

Only some check groups, without colour codes:

```cmd class=assessment
winPEASx64.exe systeminfo userinfo notcolor
```

The PowerShell version, with the output saved to a file:

```powershell class=assessment
.\winPEAS.ps1 | Out-File -FilePath winpeas_output.txt
```

On the analysis host, convert winPEAS output to JSON and then HTML with
the PEASS-ng parsers:

```bash class=assessment
python3 peas2json.py winpeas_output.txt peass.json
python3 json2html.py peass.json peass.html
```

PowerUp: load the script into the session, then run every check and write
the HTML report:

```powershell class=assessment
. .\PowerUp.ps1
Invoke-PrivescAudit -Format HTML
```

Single PowerUp checks:

```powershell class=assessment
Get-UnquotedService
Get-ModifiableServiceFile
Get-ModifiableService
Get-RegistryAlwaysInstallElevated
```

PrivescCheck with the extended checks, writing text and HTML reports:

```powershell class=assessment
. .\PrivescCheck.ps1
Invoke-PrivescCheck -Extended -Report TXT,HTML -FilePath PrivescCheck_report
```

Seatbelt's system group, saved to a file:

```cmd class=assessment
Seatbelt.exe -group=system -outputfile="C:\Temp\seatbelt.txt"
```

SharpUp, all checks regardless of the current integrity level:

```cmd class=assessment
SharpUp.exe audit
```

## Important parameters

| Tool | Option | Meaning |
|---|---|---|
| winPEAS | `log` | Write to `out.txt` instead of the console |
| winPEAS | `notcolor` | No ANSI colours (for saved output) |
| winPEAS | `domain` | Add domain checks |
| winPEAS | `-vulnpackages` | Send installed package names and versions to an online lookup. Leaves the host's software list with a third party; check the rules of engagement first |
| PowerUp | `-Format Object`, `List`, `HTML` | Output type of `Invoke-PrivescAudit` |
| PrivescCheck | `-Extended`, `-Audit`, `-Risky` | Add more checks, configuration-audit checks, or checks likely to trigger EDR counter-measures |
| PrivescCheck | `-Report TXT,HTML,CSV,XML` or `ALL`; `-FilePath <prefix>` | Report formats; file name prefix (the extension is added) |
| Seatbelt | `-group=<name>` | Run a group of commands (`all`, `user`, `system`, `misc`, ...) |
| Seatbelt | `-full` | Do not filter results (for example, include Microsoft services) |
| Seatbelt | `-outputfile=<path>` | Write to a file; a `.json` extension gives JSON |
| SharpUp | `audit` | Run checks even when already elevated |

## Common mistakes

- Using options from blog posts or the notes without checking the tool's
  help or source: PowerShell rejects unknown parameters, so a wrong switch
  means no check ran at all.
- Treating every highlighted line as exploitable. Confirm permissions with
  `icacls` or AccessChk, and check whether a service can actually be
  restarted by the user.
- Running PowerUp's abuse functions during an assessment that only allows
  checks; they create users, replace binaries and change services.
- Saving colour output to a file and then searching it: escape codes break
  `findstr`. Use `notcolor` or the parsers.
- Leaving the tools and their output on the host. Record where they were
  placed and remove them at the end; see
  [Evidence and clean-up](../post-exploitation/evidence-and-cleanup.md).

## Detection opportunities

- **Signatures:** Microsoft Defender and most EDRs detect winPEAS,
  PowerUp, PowerView, Powermad, PowerCat and PowerSharpPack by name, hash
  and content. A detection on a server is worth investigating even if the
  file was blocked.
- **PowerShell logging:** script block logging (event 4104) records the
  function names (`Invoke-PrivescAudit`, `Get-ModifiableServiceFile`,
  `Invoke-PrivescCheck`) and the decoded content of reflectively loaded
  scripts. AMSI scans the same content before it runs.
- **Behaviour:** a burst of service, registry and file-permission queries
  from one process (`sc qc`, ACL reads across `C:\Program Files`), and
  reads of `Unattend.xml`, `SiteList.xml` and Group Policy preference files.
- **Process creation:** .NET assemblies named `Seatbelt.exe`,
  `SharpUp.exe` or `winPEAS*.exe` in user-writable folders (event 4688 or
  Sysmon event 1), or renamed binaries with the same original file name in
  their version information.

## Mitigation

- The tools only find what is there: fix the service, registry and file
  permission issues they report, and remove stored credentials.
- Turn on PowerShell script block logging and transcription, and keep AMSI
  enabled; [Constrained Language Mode](../defense-evasion/security-control-bypass.md#applocker-and-constrained-language-mode)
  with application control blocks most PowerShell tooling.
- Run these tools yourself on a schedule from a defensive point of view,
  for example Seatbelt's `system` group on a sample of hosts, to catch drift.
