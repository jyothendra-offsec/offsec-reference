---
title: Privileges, tokens and the Potato family
description: How Windows access tokens and privileges work, which privileges amount to administrative or SYSTEM access, how the Potato tools turn SeImpersonatePrivilege into SYSTEM, what the source notes get wrong about each tool and privilege, the privileged built-in groups, and how to detect and limit privilege abuse.
class: sensitive
status: unverified
origin: privilege-escalation/windows-privesc.md §3, §12
related:
  - windows-security/index
  - windows-security/enumeration
  - windows-security/services
  - windows-security/user-account-control
  - credentials/windows-credential-stores
  - defense-evasion/process-injection
  - active-directory/index
references:
  - ms-access-tokens
  - ms-privilege-constants
  - ms-impersonation-levels
  - ms-user-rights
  - ms-impersonate-client-right
  - ms-adjusttokenprivileges
  - ms-service-user-accounts
  - ms-security-groups
  - ms-event-4703
  - ms-event-4673
  - ms-event-4688
  - ms-secedit-export
  - ms-auditpol-get
  - ms-driver-block-rules
  - ms-lsa-protection
  - ms-mdi-print-spooler
  - leeholmes-token-privileges
  - priv2admin
  - foxglove-rottenpotato
  - decoder-roguepotato
  - itm4n-printspoofer
  - itm4n-localservice-privileges
  - repo-hotpotato
  - repo-juicypotato
  - repo-roguepotato
  - repo-printspoofer
  - repo-efspotato
  - repo-sharpefspotato
  - repo-godpotato
  - repo-sigmapotato
  - repo-dcompotato
  - repo-sweetpotato
  - nvd-cve-2016-3225
  - ms-ms16-075
  - ms-ms16-077
  - metasploit-getsystem
  - attack-t1134
  - attack-t1134-001
  - attack-t1134-002
  - attack-t1068
---

## Overview

Every Windows process runs with an **access token** that names its user,
its groups, its integrity level and its **privileges**. Privileges are
system-wide rights such as "back up files" or "debug programs", assigned
through the User Rights Assignment policy and checked by the kernel no
matter what an object's access control list says. Several of them are
equivalent to full control of the machine. Service accounts hold one of the
most useful by default: **SeImpersonatePrivilege**, which a family of tools
known as "potatoes" turns into a SYSTEM process.

The notes cover this in OSCP 7.4 (checking, enabling and tabulating
privileges, FullPowers), 7.14 (eleven Potato tools) and 7.15.2 to 7.15.7
(individual privileges), OSEP 7.4 (impersonation tooling) and sections 3 and
12 of the earlier Windows file. Most of the material is a weaponised command
per tool; it is kept here as concept, with the mechanism, the conditions it
needs and how to see it.

The privilege table in OSCP 7.4.3 reproduces Grzegorz Tworek's
[Priv2Admin](https://github.com/gtworek/Priv2Admin) project, including its
credits to daem0nc0re's proof-of-concept code and to Aurélien Chalot. That
project is the authoritative version; the table further down is a summary in
this reference's own words. The source credits page notes that this part of
the notes appears to be adapted from Emmanuel Solis's published OSCP notes
(see [Sources and credits](../sources-and-credits.md)).

## Purpose

- Read `whoami /priv` correctly, including disabled privileges.
- Know which privileges and built-in groups are equivalent to
  administrative access, and why.
- Understand the impersonation mechanism behind the Potato tools well enough
  to judge where they apply and how to detect them.
- Audit which accounts hold dangerous privileges, and reduce them.

## Technical explanation

### Access tokens and privileges

A **primary token** is attached to each process. A thread can also carry an
**impersonation token**, which lets a server act as one of its clients for
the duration of a request. When a client connects to a named pipe, an RPC
endpoint or a COM server, it chooses how far the server may impersonate it:
*Anonymous*, *Identification* (the server may read the client's identity but
not act as it), *Impersonation* (the server may act as the client on the
local machine) or *Delegation* (also on remote machines).

A privilege in a token is either enabled or disabled. Most privileges are
present but disabled until a program that needs one enables it, which limits
accidents. `whoami /priv` lists every privilege the token holds and its
state.

### Checking and enabling privileges

OSCP 7.4.1 makes the key point correctly: a privilege shown as *Disabled* is
still usable, because the process can enable it. The Windows function for
this is `AdjustTokenPrivileges`, which enables or disables privileges that
are already in the token. It cannot add a privilege the token does not hold.

The notes call the entries "tokens" ("enable all the tokens"); they are
privileges within one token. OSCP 7.4.2 includes a script,
`EnableAllTokenPrivs.ps1`, that calls `AdjustTokenPrivileges` through C#
compiled at run time with PowerShell's `Add-Type`. The notes credit it to
Lee Holmes, whose 2010 post
[Adjusting Token Privileges in PowerShell](https://leeholmes.com/adjusting-token-privileges-in-powershell)
introduced the technique. The script is not reproduced here: it is
third-party code, and the post is the place to read it. Tools that need a
privilege enable it themselves, so a separate enabling step is rarely
necessary.

### Service accounts and FullPowers

The built-in service accounts **LOCAL SERVICE** and **NETWORK SERVICE**,
IIS application pool identities and many vendor service accounts hold
SeImpersonatePrivilege and SeAssignPrimaryTokenPrivilege by default, because
services must impersonate their clients. Code execution inside a web
application, a database or a print processor therefore usually arrives with
these privileges.

A service can declare the privileges it needs (`RequiredPrivileges`), and
the Service Control Manager removes the rest from its token. OSCP 7.4.4 and
OSEP 7.4.7 describe [FullPowers](tool:fullpowers) by itm4n for the case
where a service account's token has been stripped this way. The tool rests
on itm4n's finding, described in
[Give me back my privileges! Please?](https://itm4n.github.io/localservice-privileges/),
that a scheduled task created by the same account runs with the account's
default privilege set, which includes the impersonation privileges. Two
conclusions follow: a stripped privilege list is not a security boundary for
LOCAL SERVICE or NETWORK SERVICE, and any process running as those accounts
should be treated as close to SYSTEM. The notes' download command spells
`certutil` as `cerutil`.

### Privilege reference

Priv2Admin sorts privileges by what holding one gives: **Admin** (a route to
administrative or SYSTEM access), **Threat** (damage to security without
full control, such as forging or erasing audit records), **Availability**
(can stop or degrade the system) or **None**. The rows below cover the
privileges the notes discuss. Default holders are those of a member server
or workstation unless stated.

| Privilege | Default holders | Priv2Admin impact | Why it matters |
|---|---|---|---|
| SeImpersonatePrivilege | Administrators, LOCAL SERVICE, NETWORK SERVICE, SERVICE | Admin | Act as any client that connects at Impersonation level; the Potato tools arrange for SYSTEM to be that client |
| SeAssignPrimaryTokenPrivilege | LOCAL SERVICE, NETWORK SERVICE | Admin | Start a process with another token (`CreateProcessAsUser`); same route as above |
| SeBackupPrivilege | Administrators, Backup Operators | Admin | Read any file or registry key regardless of its ACL, including the SAM and SYSTEM hives |
| SeRestorePrivilege | Administrators, Backup Operators | Admin | Write any file or key and set its owner regardless of its ACL |
| SeTakeOwnershipPrivilege | Administrators | Admin | Become owner of any object, then grant yourself access to it |
| SeDebugPrivilege | Administrators | Admin | Open any process, including SYSTEM processes and LSASS |
| SeLoadDriverPrivilege | Administrators; also Print Operators on domain controllers | Admin | Load a kernel driver, such as a signed driver with a known flaw |
| SeManageVolumePrivilege | Administrators | Admin | Perform volume maintenance, which public tools use to rewrite the volume's security descriptors |
| SeTcbPrivilege | None (SYSTEM only) | Admin | "Act as part of the operating system": build tokens with any groups |
| SeCreateTokenPrivilege | None (LSASS only) | Admin | Create a token from scratch, including Administrators membership |
| SeTrustedCredManAccessPrivilege | None (Winlogon only) | Threat | Read other users' Credential Manager contents |
| SeSecurityPrivilege | Administrators | Threat | Manage, clear and resize the Security event log |
| SeAuditPrivilege | LOCAL SERVICE, NETWORK SERVICE | Threat | Write events into the Security log |
| SeSystemtimePrivilege | Administrators, LOCAL SERVICE | Threat | Change the clock, corrupting log timelines |
| SeShutdownPrivilege | Users on workstations | Availability | Shut the system down; the notes use it to restart a modified service |
| SeChangeNotifyPrivilege | Everyone | None | Bypass traverse checking; held by everyone |

### The Potato family

All Potato tools solve one problem. A process holding SeImpersonatePrivilege
can impersonate any client that authenticates to it at Impersonation level.
The tool therefore needs a SYSTEM process to authenticate to an endpoint it
controls, such as a local named pipe or a local COM or RPC server. Each
tool finds a different way to cause that authentication (coercion). Once it
holds a SYSTEM impersonation token, it starts a new process with
`CreateProcessWithTokenW`, which needs SeImpersonatePrivilege, or with
`CreateProcessAsUser`, which needs SeAssignPrimaryTokenPrivilege. Microsoft
has closed specific coercion routes over the years (Hot Potato's relay, Juicy
Potato's local OXID resolver) but not the underlying model: an account
trusted to impersonate its clients is trusted with whatever it
impersonates.

The notes give, for each tool, a "normal" command, a reverse-shell command
and a pair of commands that create a local administrator with a hard-coded
name and password. None of these are reproduced. The table records each
tool's coercion route and the conditions its own documentation states, with
the notes' errors.

| Tool and authors | How it obtains a SYSTEM authentication | Conditions from the project's documentation | Corrections to the notes |
|---|---|---|---|
| [Hot Potato](https://github.com/foxglovesec/Potato), FoxGlove Security, 2016 | Spoofs NBNS replies so that Windows fetches a proxy configuration (WPAD) from a local HTTP server, then relays the resulting NTLM authentication to the local SMB server | Windows 7, 8, 10, Server 2008 and 2012 before the June 2016 fixes MS16-075 (CVE-2016-3225, SMB reflection) and MS16-077 (WPAD and NetBIOS). Does not need SeImpersonatePrivilege | The binary is `Potato.exe` and `-ip` takes the local address as its value; the notes' `HotPotato.exe -ip -cmd` passes none |
| Rotten Potato, Stephen Breen and Chris Mallz (FoxGlove), 2016 | Asks DCOM to activate the BITS object, makes the activation authenticate over NTLM to a local listener, and captures the token | The original release required a Meterpreter session and its `incognito` extension; superseded by RottenPotatoNG and Juicy Potato | Running the binary alone gives no shell: the token had to be impersonated with `incognito` straight away, because it did not persist |
| [Juicy Potato](https://github.com/ohpe/juicy-potato), decoder_it and Guitro, 2018 | Rotten Potato generalised: choice of COM object (CLSID), listening port and process-creation function | Stops working on Windows 10 1809 and Server 2019, where the OXID resolver can no longer be pointed at a local port | The CLSID must be one that exists and runs as SYSTEM on the target release, which is why the notes say "use the correct CLSID" |
| [RoguePotato](https://github.com/antonioCoco/RoguePotato), splinter_code and decoder_it, 2020 | Redirects the OXID resolution of a DCOM activation to a resolver on another machine, which answers with a named pipe on the target | Needs a machine the target can reach on TCP 135 that forwards to the rogue resolver | `-r` is that redirector's address, not necessarily the tester's machine |
| [PrintSpoofer](https://github.com/itm4n/PrintSpoofer), itm4n, 2020 | Makes the Print Spooler connect to a named pipe whose path passes the spooler's validation but resolves to a pipe the tool owns | Windows 10 and Server 2016 and 2019; the Print Spooler service must be running | The notes' usage matches the tool (`-c`, `-i`, `-d`) |
| [EfsPotato](https://github.com/zcgonvh/EfsPotato), zcgonvh | Calls the Encrypting File System RPC interface (MS-EFSR) with a path that makes the service open a local pipe | Usage is `EfsPotato <command> [pipe]`, with the pipe one of `lsarpc`, `efsrpc`, `samr`, `lsass` or `netlogon` | There is no `-c` option; the notes' reverse-shell and user-creation lines use one |
| [SharpEfsPotato](https://github.com/bugch3ck/SharpEfsPotato), bugch3ck | The same EFS RPC route, built from SweetPotato and cube0x0's SharpEfsTrigger | `-p` program and `-a` arguments | Usage in the notes matches |
| [GodPotato](https://github.com/BeichenDream/GodPotato), BeichenDream, 2023 | Exploits how the RPCSS service handles OXID resolution, without the restrictions that ended Juicy Potato | Windows 8 to 11 and Server 2012 to 2022 | The notes list Windows 7 and Server 2012 and 2016 only, which is wrong in both directions |
| [SigmaPotato](https://github.com/tylerdotrar/SigmaPotato), tylerdotrar | A fork of GodPotato that adds in-memory loading through .NET reflection and a built-in reverse shell | Same as GodPotato | OSEP 7.4.6 covers the reflection-loading variant |
| [DCOMPotato](https://github.com/zcgonvh/DCOMPotato), zcgonvh | Passes a crafted COM object to a SYSTEM service whose DCOM settings allow impersonation by default | Two services: PrintNotify (Windows Server 2012 R2 and later) and McpManagementService (Server 2022 only) | The project builds `PrinterNotifyPotato.exe` and `McpManagementPotato.exe`, which take the command as their only argument; there is no `DCOMPotato.exe -c`, and the notes' Windows 7 and Server 2008 R2 targets are wrong |
| [SweetPotato](https://github.com/CCob/SweetPotato), CCob | A collection: the DCOM, WinRM, EFS RPC and PrintSpoofer methods behind one interface | `-p` program (default `cmd.exe`), `-a` its arguments, `-e` method | The notes put the whole command in `-a`, which passes it as arguments to `cmd.exe`; without `/c` nothing runs |

The earlier file also names JuicyPotatoNG (decoder_it and splinter_code, 2022),
which revived the Juicy Potato approach on newer releases, and DeadPotato,
whose documentation could not be verified for this reference.

OSEP 7.4 adds four related techniques, kept as concept:

- **Meterpreter `getsystem`** (OSEP 7.4.1). Current Metasploit versions
  include named-pipe impersonation techniques using the Print Spooler and
  the EFS RPC interface as coercion; the notes select them with `-t 5` and
  `-t 6`. Technique numbers vary between versions; `getsystem -h` lists
  them.
- **`incognito`** (OSEP 7.4.2), a Meterpreter extension that lists the
  tokens present on the host and impersonates one.
- **SpoolSample with a pipe server** (OSEP 7.4.3 to 7.4.5). SpoolSample, by
  Lee Christensen, calls the Print System Remote Protocol (MS-RPRN) so that
  the spooler on a host authenticates to a path chosen by the caller.
  Pointed at a named pipe served by a tool such as SharpPrintSpoofer, this is
  PrintSpoofer split into two programs. The notes check
  `\\<host>\pipe\spoolss` to confirm that the spooler is reachable.
- **In-memory loading of SigmaPotato** (OSEP 7.4.6), which avoids writing
  the tool to disk but not the process creation it causes.

### Other privileges in the notes

OSCP 7.15 and the earlier file give one route per privilege.

- **SeAssignPrimaryTokenPrivilege** (7.15.2) is used like SeImpersonate, with
  the Juicy Potato and RoguePotato tools.
- **SeBackupPrivilege** (7.15.3) lets the holder save the SAM and SYSTEM
  hives and extract local password hashes offline (see
  [Windows credential stores](../credentials/windows-credential-stores.md#sam-and-lsa-secrets)).
  The earlier file also copies `C:\Windows\NTDS\ntds.dit` with
  `robocopy /b`. Backup mode bypasses the file's ACL but not the fact that
  the running directory service holds the file open, so on a live domain
  controller the copy has to come from a volume shadow copy
  ([NTDS.dit and shadow copies](../credentials/windows-credential-stores.md#ntdsdit-and-shadow-copies)).
- **SeDebugPrivilege** (7.15.4) allows opening SYSTEM processes, which
  public tools use to duplicate a SYSTEM token or to start a process with a
  SYSTEM process as its parent; it also allows reading LSASS memory. The
  notes find a SYSTEM process ID with `ps`, which in PowerShell is
  `Get-Process` and does not show process owners; `tasklist /v` or
  `Get-Process -IncludeUserName` in an elevated session does.
- **SeImpersonatePrivilege** (7.15.5): the Potato family above.
- **SeManageVolumePrivilege** (7.15.6). The public tool used in the notes
  uses volume maintenance rights to replace the Administrators group with
  the Users group in the security descriptors of the system volume, after
  which ordinary users can write to `C:\Windows\System32`. The notes then
  place a DLL that the WMI service loads when `systeminfo` runs.

> [!WARNING]
> **Needs review:** The notes say the planted DLL runs "as Administrator".
> The DLL is loaded by the WMI provider host that answers `systeminfo`'s
> query, which normally runs as NETWORK SERVICE, so the expected result is a
> NETWORK SERVICE process, from which the impersonation route above leads to
> SYSTEM. This has not been tested for this reference.

- **SeRestorePrivilege** (7.15.7). Two routes: replacing the accessibility
  program `Utilman.exe` in `System32` with `cmd.exe`, so that the Ease of
  Access button on the logon screen starts a SYSTEM command prompt, or a
  public tool that uses the privilege to rewrite protected configuration and
  start a process as SYSTEM. The privilege only applies when the program
  enables it and opens files with backup semantics, which plain `ren` does
  not do. Reaching the logon screen over Remote Desktop also requires
  Network Level Authentication to be off, because with NLA the client
  authenticates before any logon screen appears.
- **SeTakeOwnershipPrivilege**: take ownership of a protected file or key,
  then change its ACL; Priv2Admin lists the built-in `takeown` and `icacls`
  for this.
- **SeLoadDriverPrivilege**: load a legitimately signed driver with a known
  vulnerability ("bring your own vulnerable driver") and exploit it to run
  code in the kernel, or unload security-product drivers.
- **SeTcbPrivilege** and **SeCreateTokenPrivilege**: construct a token that
  contains the Administrators group. Priv2Admin links proof-of-concept code
  by daem0nc0re and gtworek.

### Privileged built-in groups

Section 12 of the earlier file lists groups whose members can reach
administrative access without being administrators:

| Group | Why it is privileged |
|---|---|
| Backup Operators | Holds SeBackupPrivilege and SeRestorePrivilege, so can read the SAM, SYSTEM and, on a domain controller, the directory database |
| Server Operators (domain controllers) | Can log on to domain controllers and reconfigure and restart services, which run as SYSTEM |
| Print Operators (domain controllers) | Holds SeLoadDriverPrivilege on domain controllers |
| DnsAdmins | Can configure the DNS Server service to load a plug-in DLL, which the service, running as SYSTEM on a domain controller, loads at restart |
| Hyper-V Administrators | Full control of virtual machines, including the virtual disks of any virtualised domain controller |
| Event Log Readers | Can read event logs; not a route to administration, but logs that record command lines can contain credentials |

## Relevant tools

- [Potato tools](tool:potato-tools), [PrintSpoofer](tool:printspoofer) and
  [FullPowers](tool:fullpowers): the impersonation tools discussed above.
- [Process Monitor](tool:process-monitor) and [Sysmon](tool:sysmon) for
  observing named-pipe and process activity in a lab.
- [AccessChk](tool:accesschk): `accesschk -a <privilege>` lists the
  accounts that hold a privilege on the local machine.
- [Mimikatz](tool:mimikatz), which uses SeDebugPrivilege to read LSASS; see
  [Windows credential stores](../credentials/windows-credential-stores.md).

## Safe technical references

The current token's privileges and their state:

```cmd class=assessment
whoami /priv
```

Which accounts hold the dangerous privileges, from the local security policy.
Run elevated; `accesschk -a` gives the same answer one privilege at a time:

```cmd class=defensive
secedit /export /cfg %TEMP%\user-rights.inf /areas USER_RIGHTS
findstr /i "SeImpersonate SeAssignPrimaryToken SeBackup SeRestore SeDebug SeLoadDriver SeTakeOwnership SeManageVolume SeTcb SeCreateToken" %TEMP%\user-rights.inf
```

```cmd class=defensive
accesschk.exe -accepteula -q -a SeImpersonatePrivilege
```

Members of the privileged local groups:

```powershell class=defensive
'Administrators','Backup Operators','Hyper-V Administrators','Event Log Readers' | ForEach-Object { $g = $_; Get-LocalGroupMember -Group $g -ErrorAction SilentlyContinue | Select-Object @{n='Group';e={$g}}, Name, PrincipalSource }
```

The privileges a service restricts itself to, if it declares any:

```cmd class=assessment
sc qprivs Spooler
```

Whether the Print Spooler runs where it is not needed:

```powershell class=defensive
Get-Service -Name Spooler | Select-Object Name, Status, StartType
```

Signs that an accessibility program has been replaced or redirected. A
replaced `Utilman.exe` reports another original file name, and a debugger
value hijacks it without touching the file:

```powershell class=defensive
'Utilman.exe','sethc.exe','osk.exe','Magnify.exe','Narrator.exe' | ForEach-Object { $f = Get-Item "$env:windir\System32\$_"; [pscustomobject]@{File=$_; OriginalFilename=$f.VersionInfo.OriginalFilename} }
```

```cmd class=defensive
reg query "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\utilman.exe" /v Debugger
reg query "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\sethc.exe" /v Debugger
```

Whether privilege-use auditing is on:

```cmd class=defensive
auditpol /get /subcategory:"Token Right Adjusted Events"
auditpol /get /subcategory:"Sensitive Privilege Use"
```

## Important parameters

| Item | Meaning |
|---|---|
| Privilege state *Enabled* / *Disabled* | Both mean the privilege is held; *Disabled* only means not currently switched on |
| Impersonation level *Identification* | The server may read the client's identity but not act as it; Potato tools need *Impersonation* |
| `CreateProcessWithTokenW` | Starts a process with another token; requires SeImpersonatePrivilege |
| `CreateProcessAsUser` | Starts a process with another primary token; requires SeAssignPrimaryTokenPrivilege |
| `RequiredPrivileges` (service) | The privileges a service keeps; the rest are removed from its token at start |
| `secedit /areas USER_RIGHTS` | Exports only the user rights assignments |
| `accesschk -a` | Lists the accounts holding a named privilege or right |

## Common mistakes

- Treating a disabled privilege as missing, or believing a privilege can be
  added to a running token.
- Using a Potato tool's documented targets from the notes without checking
  the project's own documentation: several are wrong (GodPotato, DCOMPotato).
- Passing options a tool does not have (`EfsPotato -c`, `DCOMPotato.exe -c`)
  or a whole command line as arguments to `cmd.exe` without `/c`
  (SweetPotato).
- Assuming Juicy Potato works on Windows 10 1809, Server 2019 or later.
- Expecting `robocopy /b` to copy the live `ntds.dit`.
- Believing that a service account with a stripped privilege list is
  contained; FullPowers shows otherwise.
- Reading Event Log Readers as an administrative group.

## Detection opportunities

- **Unexpected SYSTEM processes from service accounts.** The clearest signal
  of a Potato tool is a process running as SYSTEM whose parent runs as a
  service account such as `IIS APPPOOL\*`, NETWORK SERVICE, LOCAL SERVICE or
  a SQL Server account. Sysmon event 1 records both the user and the parent
  user; security event 4688 records the new process's account and its
  creator.
- **Named pipes.** Sysmon events 17 and 18 record pipe creation and
  connection. PrintSpoofer-style pipes have names ending in `\pipe\spoolss`
  under an extra path element; RoguePotato and the EFS tools create
  randomly named pipes that a SYSTEM service then connects to.
- **Coercion traffic.** Calls to the EFS RPC interface or the spooler's
  change-notification function from a non-administrative process are
  unusual; Microsoft Defender for Identity and EDR products alert on them.
  An outbound TCP 135 connection from a server to a workstation fits
  RoguePotato.
- **Privilege use.** Event 4703 records privileges being enabled (for
  example SeDebugPrivilege by a script), and event 4673 records sensitive
  privilege use. PowerShell script block logging records `Add-Type` code
  that calls `AdjustTokenPrivileges`.
- **SeManageVolume and SeRestore abuse.** File writes to
  `C:\Windows\System32` by non-installer processes, a changed security
  descriptor on the system volume, a new `tzres.dll` under
  `System32\wbem`, and any change to `Utilman.exe`, `sethc.exe` or their
  Image File Execution Options keys.
- **Driver loading.** New kernel drivers (Sysmon event 6, service
  installation events 4697 and 7045) outside software deployment, and
  drivers on Microsoft's vulnerable-driver blocklist.
- **Group changes.** Additions to Backup Operators, Server Operators, Print
  Operators, DnsAdmins and Hyper-V Administrators (event 4732 for local
  groups, 4728 and 4756 for domain groups), and changes to the DNS server's
  `ServerLevelPluginDll` setting.

The ATT&CK techniques are Access Token Manipulation (T1134) with Token
Impersonation/Theft (T1134.001) and Create Process with Token (T1134.002),
and Exploitation for Privilege Escalation (T1068) for the driver and
kernel routes.

## Mitigation

- **Treat SeImpersonatePrivilege as SYSTEM-equivalent.** Code execution in a
  service that holds it is a SYSTEM compromise in practice. Run web
  applications and databases with the least-privileged identity available,
  isolate them on their own hosts, and patch the application layer, which is
  where the foothold comes from.
- **Remove coercion paths.** Disable the Print Spooler on servers that do
  not print, and on domain controllers in particular. Keep systems patched,
  which closed the Hot Potato and later relay routes.
- **Limit privileged groups.** Keep Backup Operators, Server Operators, Print
  Operators, DnsAdmins and Hyper-V Administrators empty or tightly
  controlled, and monitor their membership.
- **Protect the kernel and LSASS.** Enable memory integrity (HVCI) and the
  vulnerable driver blocklist against driver loading; enable LSA protection
  and Credential Guard against SeDebugPrivilege abuse.
- **Restrict what can run.** Application control (App Control for Business
  or AppLocker) blocks unsigned tools such as the Potato binaries in the
  directories a service account can write to.
- **Audit privilege use** with the Token Right Adjusted and Sensitive
  Privilege Use subcategories, and forward the events.
