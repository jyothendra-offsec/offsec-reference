---
title: Windows kernel and component vulnerabilities
description: How to read a Windows host's build and patch level, how missing-update tools such as WES-NG work and where they mislead, and the vulnerabilities named in the source notes (CVE-2023-29360, PrintNightmare, HiveNightmare, Zerologon, Win32k) with what each affects and which update fixes it.
class: sensitive
status: unverified
origin: privilege-escalation/windows-privesc.md §10
related:
  - windows-security/index
  - windows-security/enumeration
  - windows-security/assessment-tools
  - credentials/windows-credential-stores
  - active-directory/dc-vulnerabilities
references:
  - ms-systeminfo
  - ms-get-hotfix
  - ms-get-ciminstance
  - ms-wmic-removal
  - repo-wesng
  - msrc-update-guide
  - ms-kb5027215
  - nvd-cve-2023-29360
  - nvd-cve-2021-34527
  - nvd-cve-2021-1675
  - msrc-cve-2021-36934
  - nvd-cve-2020-1472
  - nvd-cve-2022-21882
  - cisa-kev
  - ms-driver-block-rules
  - attack-t1068
---

## Overview

When no configuration weakness is found, the remaining route to SYSTEM on
a Windows host is a vulnerability in the kernel or in a privileged
component: a driver, the print spooler, Win32k or a service. Whether a host
is exposed depends on two facts: its exact build and the updates installed.
Both can be read without administrator rights.

The source notes cover this in OSCP 7.15 ("Exploits", with CVE-2023-29360)
and §10 of the earlier Windows file, which lists WES-NG and five CVEs. This
page keeps the inventory and matching steps, corrects the notes, and
describes each vulnerability without exploit code. Kernel exploits can
crash the host; on anything other than a disposable lab machine, prefer
reporting the missing update to running one.

## Purpose

- Record the build, edition, architecture and installed updates.
- Turn that into a list of candidate vulnerabilities, and weed out false
  positives.
- Know what the commonly cited CVEs actually affect.

## Technical explanation

### Builds and cumulative updates

Since Windows 10, Microsoft ships one *cumulative* update per month for
each version. Installing the latest one fixes everything earlier, so the
build number (for example `10.0.19045.3086`) is a more reliable measure of
patch level than the list of KB numbers, which shows only the updates
installed since the last one that superseded them. Each Windows version gets
its own KB number for the same month: the June 2023 update is KB5027215 on
Windows 10 21H2 and 22H2, but KB5027219 on Windows 10 1607 and Server
2016, KB5027222 on 1809 and Server 2019, KB5027225 on Server 2022,
KB5027223 on Windows 11 21H2 and KB5027231 on Windows 11 22H2.

### How missing-update tools work

[WES-NG](https://github.com/bitsadmin/wesng) parses the output of
`systeminfo`, works out the product, and compares the installed KB numbers
with a CSV of Microsoft's Security Update Guide data. Every vulnerability
whose fixing KB (or a KB that supersedes it) is not installed is reported.
Its limitations follow from that design:

- **Product detection can be wrong.** In a test with a Windows 10 22H2
  (build 19045) `systeminfo` file, WES-NG 1.03 reported the product as
  "Windows 10 Version 21H2". Check the "Operating System" block it prints,
  and give the product with `--os` when it is wrong.
- **Superseded updates.** A host with the latest cumulative update can be
  reported as missing older KBs. `-d` (`--usekbdate`) hides vulnerabilities
  fixed before the newest installed KB; `--muc-lookup` checks the Microsoft
  Update Catalog for superseding updates.
- **Mitigations are invisible.** A vulnerable component that is disabled
  (the spooler service stopped, a driver blocked) is still reported.

Watson, the .NET tool in the notes' tool list, runs on the host instead.
Its README lists support for Windows 10 1507 to 2004 and Server 2016 and
2019 only, so it says nothing about current builds.

### The vulnerabilities in the notes

| CVE | Name | Component | What it allows | Notes' error |
|---|---|---|---|---|
| CVE-2023-29360 | — | Microsoft Streaming Service (`mskssrv.sys`), a kernel driver | Local elevation to SYSTEM | KB5027215 is the fix only for Windows 10 21H2 and 22H2; other versions have their own June 2023 KB (see above) |
| CVE-2021-1675 | PrintNightmare (first part) | Print Spooler | Initially published as local elevation; later rated remote code execution. Closely related to CVE-2021-34527 | — |
| CVE-2021-34527 | PrintNightmare | Print Spooler (`RpcAddPrinterDriverEx`) | Remote code execution as SYSTEM by authenticated users, and local elevation | — |
| CVE-2021-36934 | HiveNightmare, SeriousSAM | ACLs on `C:\Windows\System32\config` | Standard users can read SAM, SYSTEM and SECURITY from existing Volume Shadow Copies | The readable ACL alone is not enough: a shadow copy must exist. Fixing needs the update *and* deleting existing shadow copies |
| CVE-2020-1472 | Zerologon | Netlogon on domain controllers | Unauthenticated takeover of a domain controller's machine account | Not a local kernel issue; see [Domain controller vulnerabilities](../active-directory/dc-vulnerabilities.md). Exploiting it breaks the DC's machine account |
| CVE-2022-21882 | — | Win32k (`win32kfull.sys`) | Local elevation to SYSTEM | — |

The OSCP notes show CVE-2023-29360 being run from a standard user's
desktop and ending in `nt authority\system`. The point to take from that
transcript is the version line it prints (`10.0.22621.1555`, Windows 11
22H2 before June 2023) — the build alone was enough to predict exposure.

## Relevant tools

- `systeminfo`, [Get-HotFix](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-hotfix)
  and `Get-CimInstance` for the inventory.
- [WES-NG](tool:wes-ng) for matching against Microsoft's data.
- The [Security Update Guide](https://msrc.microsoft.com/update-guide) and
  CISA's [Known Exploited Vulnerabilities catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)
  for confirming a candidate and its priority.

## Safe technical references

Build, edition and architecture:

```cmd class=assessment
systeminfo | findstr /B /C:"OS Name" /C:"OS Version" /C:"System Type"
```

```powershell class=assessment
Get-CimInstance -ClassName Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, OSArchitecture
Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' | Select-Object DisplayVersion, CurrentBuild, UBR
```

`UBR` is the revision after the build number (the `3086` in
`19045.3086`), which identifies the cumulative update installed.

Installed updates, newest first. `wmic qfe` returns the same data but WMIC
is being removed from Windows:

```powershell class=assessment
Get-HotFix | Sort-Object -Property InstalledOn -Descending | Select-Object HotFixID, Description, InstalledOn
```

Save `systeminfo` output for offline matching, then on the analysis host
update WES-NG's definitions and list elevation-of-privilege candidates with
public exploits:

```cmd class=assessment
systeminfo > systeminfo.txt
```

```bash class=assessment
wes.py --update
wes.py systeminfo.txt -i "Elevation of Privilege" -e -d
```

WES-NG prints the detected operating system first; check it before
reading the list. Each finding shows the CVE, the KB that fixes it, the
affected component, severity, impact and exploit links, and the summary
lists the missing KBs.

HiveNightmare exposure: the ACL on the SAM hive, and whether any shadow
copies exist (listing shadow copies needs an elevated prompt):

```cmd class=assessment
icacls C:\Windows\System32\config\SAM
vssadmin list shadows
```

`BUILTIN\Users:(I)(RX)` in the `icacls` output means the hive's ACL is
vulnerable.

Whether the print spooler is running, which PrintNightmare needs:

```powershell class=assessment
Get-Service -Name Spooler | Select-Object Status, StartType
```

## Important parameters

| WES-NG option | Effect |
|---|---|
| `--update` (`-u`) | Download the latest definitions (`definitions.zip`) |
| `-i "Elevation of Privilege"` | Only show this impact |
| `-e` | Only show vulnerabilities with known public exploits |
| `-d` | Hide vulnerabilities fixed by KBs older than the newest installed one |
| `--muc-lookup` | Ask the Microsoft Update Catalog about superseding KBs |
| `--os` | Set the product when detection is wrong |

## Common mistakes

- Matching KB numbers across Windows versions: the same month's fix has a
  different number on each version.
- Trusting the product WES-NG detects without checking it.
- Reporting every WES-NG line as a finding; confirm each candidate against
  the build number and the component's state.
- Running kernel exploits on production hosts. A failure usually means a
  blue screen, and some (Zerologon) break the domain even when they
  "succeed".
- Treating HiveNightmare as fixed after the update while old shadow copies
  remain.

## Detection opportunities

- **Exploit execution:** unsigned or newly written executables in user
  folders that start a process whose token is SYSTEM while the parent runs
  as a standard user (EDR, Sysmon event 1 with parent and integrity fields).
- **Crashes:** bug checks (System event 1001, `BugCheck`) on endpoints
  often follow failed kernel exploit attempts.
- **Print spooler:** new driver files under
  `C:\Windows\System32\spool\drivers\` and events in the
  `Microsoft-Windows-PrintService/Admin` log (event 808 for driver load
  failures; 316 for added drivers in the Operational log).
- **Zerologon:** Netlogon events 5827 to 5831 on domain controllers after
  the August 2020 update.
- **Inventory:** vulnerability scanners and Microsoft Defender
  Vulnerability Management report missing updates directly.

## Mitigation

- Install cumulative updates promptly; prioritise anything in CISA's KEV
  catalog.
- Disable the print spooler where printing is not needed, above all on
  domain controllers.
- Enable the Microsoft vulnerable driver blocklist and HVCI (memory
  integrity), which block many driver exploits.
- After the HiveNightmare fix, delete existing shadow copies and create new
  ones.
- Keep domain controllers in Netlogon enforcement mode.
