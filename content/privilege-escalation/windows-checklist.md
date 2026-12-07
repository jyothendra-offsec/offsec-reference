---
title: Windows privilege escalation checklist
description: An ordered checklist for finding local privilege escalation paths on a Windows host — context, token privileges, privileged groups, services, registry policies, scheduled tasks, credentials, local services, UAC and missing updates — each item linked to the page with the commands, corrections and defences.
type: overview
class: sensitive
status: unverified
origin: privilege-escalation/windows-privesc.md
related:
  - privilege-escalation/index
  - windows-security/index
  - windows-security/enumeration
  - windows-security/assessment-tools
  - credentials/credential-hunting
references:
  - attack-t1134
  - attack-t1543-003
  - attack-t1574-001
  - attack-t1548-002
  - attack-t1068
  - lolbas
---

## Overview

Work down the list; stop and dig deeper wherever an item turns something
up. Each item names the question to answer and the page that shows how.
The commands below are read-only. Changes to services, the registry or
accounts are described on the linked pages, not here.

Corrections to the OSCP notes' version (19.3.2): the privilege is
`SeAssignPrimaryTokenPrivilege`, not "SeAssignPrimaryPrivilege"; the list
of privileges is given twice with different contents; `netsh firewall` has
been deprecated since Windows Vista in favour of `netsh advfirewall`;
`netstat -b` needs an elevated prompt; and the "disable firewall" commands
change the host's defences and are not an enumeration step (see
[Security control bypass](../defense-evasion/security-control-bypass.md#host-firewall)).
The notes' enumeration-script list includes Rubeus and SharpHound, which
are Active Directory tools, and Sherlock, which its author marks as
deprecated and which checks only bulletins from MS10-015 to MS16-135.

## Checklist

### 1. Context

- [ ] Who am I, which groups and privileges, at which integrity level?
      [Enumeration](../windows-security/enumeration.md)
- [ ] Which build and architecture, which updates?
      [Kernel and component vulnerabilities](../windows-security/kernel-vulnerabilities.md)

```cmd class=assessment
whoami /all
systeminfo | findstr /B /C:"OS Name" /C:"OS Version" /C:"System Type"
```

### 2. Rights the account already has

- [ ] `SeImpersonatePrivilege` or `SeAssignPrimaryTokenPrivilege` (service
      accounts: IIS, SQL Server): the Potato family.
- [ ] `SeBackupPrivilege`, `SeRestorePrivilege`, `SeTakeOwnershipPrivilege`,
      `SeDebugPrivilege`, `SeLoadDriverPrivilege`, `SeManageVolumePrivilege`.
- [ ] Membership in Backup Operators, Server Operators, DnsAdmins, Print
      Operators, Hyper-V Administrators or Event Log Readers.
- [ ] A service account with a reduced privilege set (FullPowers).

All in [Privileges and tokens](../windows-security/privileges-and-tokens.md).

```cmd class=assessment
whoami /priv
whoami /groups
```

### 3. Things SYSTEM runs for you

- [ ] Services you can reconfigure, whose binary, directory or registry key
      you can write, or with unquoted paths.
      [Services](../windows-security/services.md)
- [ ] DLLs that privileged programs search for in writable directories.
      [Services](../windows-security/services.md#dll-search-order-hijacking)
- [ ] AlwaysInstallElevated, writable autoruns, scheduled tasks that run
      writable files. [Registry and scheduled tasks](../windows-security/registry-and-scheduled-tasks.md)

```powershell class=assessment
Get-CimInstance -ClassName Win32_Service | Where-Object { $_.PathName -notmatch 'C:\\Windows\\' } | Select-Object Name, StartName, StartMode, PathName
schtasks /query /fo LIST /v
```

### 4. Credentials

- [ ] Unattend and sysprep files, configuration files, scripts, PowerShell
      history, saved RDP and PuTTY sessions, Wi-Fi profiles, autologon.
      [Credential hunting](../credentials/credential-hunting.md)
- [ ] Credential Manager, DPAPI, browser stores; SAM and LSA secrets if
      you are already an administrator.
      [Windows credential stores](../credentials/windows-credential-stores.md)
- [ ] Reuse: try each credential against every account and service in
      scope.

```cmd class=assessment
cmdkey /list
type %APPDATA%\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt
```

### 5. Services listening only locally

- [ ] Web servers, databases and admin consoles bound to 127.0.0.1, and the
      accounts they run as.
      [Enumeration](../windows-security/enumeration.md),
      [Tunneling and pivoting](../tunneling-and-pivoting/index.md)

```cmd class=assessment
netstat -ano | findstr LISTENING
```

### 6. Already an administrator?

- [ ] Medium integrity in an administrator's session: UAC settings decide
      whether elevation needs a prompt.
      [User Account Control](../windows-security/user-account-control.md)

### 7. Automated sweep

- [ ] Run winPEAS or PrivescCheck and confirm each finding by hand.
      [Assessment tools](../windows-security/assessment-tools.md)

### 8. Missing updates, last

- [ ] Build and installed updates against known CVEs, with WES-NG; test
      exploits only where the scope allows a crash.
      [Kernel and component vulnerabilities](../windows-security/kernel-vulnerabilities.md)
