---
title: Windows credential stores and LSASS
description: Where Windows keeps credentials — SAM, LSA secrets, cached domain credentials, LSASS memory, NTDS.dit, DPAPI and Credential Manager — how the source notes extract them with Mimikatz, registry hive copies, shadow copies and dump files, which of the notes' commands are wrong, and how LSA protection, Credential Guard and monitoring defend them.
class: sensitive
status: unverified
related:
  - credentials/index
  - credentials/ntlm
  - credentials/kerberos
  - credentials/credential-hunting
  - defense-evasion/security-control-bypass
  - active-directory/credential-access
  - windows-security/privileges-and-tokens
references:
  - attack-t1003
  - attack-t1003-001
  - attack-t1003-002
  - attack-t1003-003
  - attack-t1003-004
  - attack-t1003-005
  - attack-t1555-004
  - mimikatz
  - ms-lsa-protection
  - ms-credential-guard
  - ms-cached-logons
  - ms-dpapi
  - msrc-kb2871997
  - cisa-wdigest
  - ms-protected-users
  - ms-vssadmin-list-shadows
  - ms-cmdkey
  - ms-asr-rules
  - ms-sysmon
---

## Overview

Windows keeps credentials in several places, each protected differently.
With administrative rights on a host, most of them can be read: local
password hashes, service account passwords, the last domain logons, and the
hashes and Kerberos tickets of everyone currently logged on. On a domain
controller, the database holds every account in the domain. The source notes
cover Mimikatz (commands, one-liners for unstable shells, the Meterpreter
Kiwi extension, the PowerShell port and the LSA protection bypass), LSASS
dump files, copying registry hives and `NTDS.dit` through shadow copies, and
cached domain credentials.

## Purpose

- Know what each store holds, what protects it, and what access reads it.
- Correct the commands in the source that do not exist or do something
  else.
- Check and harden the protections, and recognise extraction in logs.

## Technical explanation

### Where Windows keeps credentials

| Store | Location | Contents | Protected by |
|---|---|---|---|
| SAM | `HKLM\SAM` (file `%WINDIR%\System32\config\SAM`) | NT hashes of local accounts | Boot key in the `SYSTEM` hive; SYSTEM-only ACL |
| LSA secrets | `HKLM\SECURITY\Policy\Secrets` | Service account passwords, the machine account password, autologon `DefaultPassword`, other stored secrets | Boot key; SYSTEM-only ACL |
| Cached domain credentials | `HKLM\SECURITY\Cache` | Verifiers for the last domain logons (default 10), used when no DC is reachable | Salted, slow DCC2 hash; key in `NL$KM` |
| LSASS memory | `lsass.exe` process | NT hashes, Kerberos tickets and keys of logged-on users; plaintext only with WDigest or some SSPs enabled | Process protection (PPL), Credential Guard |
| `NTDS.dit` | `%WINDIR%\NTDS\ntds.dit` on domain controllers | Hashes and keys of every domain account | Encrypted with a key protected by the DC's boot key; locked while AD runs |
| DPAPI / Credential Manager | `%APPDATA%\Microsoft\Credentials`, `Vault` folders | Saved RDP, network and web credentials, browser secrets | Per-user master keys derived from the user's password, backed up to the domain |
| User registry (`NTUSER.DAT`) | User profile | Application settings; some applications store reversible passwords | File ACL |

The source places SAM at `C:\Windows\System32\SAM` and
`C:\Windows.old\Windows\System32\SAM`; the hives live in the `config`
subfolder (`...\System32\config\SAM`). An old `Windows.old` folder left after
an upgrade, and shadow copies, hold older copies of all of these files that
are not locked and may have weaker ACLs.

### SAM and LSA secrets

With administrative rights, `reg save` writes copies of `HKLM\SAM`,
`HKLM\SECURITY` and `HKLM\SYSTEM` to files; the boot key in `SYSTEM` decrypts
the other two offline. The notes parse the copies with Impacket's
`secretsdump` in `LOCAL` mode, with Mimikatz `lsadump::sam` and
`lsadump::secrets` against the files, or live on the host after
`privilege::debug` and `token::elevate`. They also suggest `samdump2`, whose
own help limits it to Windows 2000 to Vista SAM files; it does not read the
AES-protected hashes of current Windows releases.

LSA secrets often contain plaintext passwords: services configured to run as
a domain account store that account's password here, and so does automatic
logon.

### Cached domain credentials

Cached logons let a laptop authenticate a domain user when no domain
controller is reachable. The cache does not store NT hashes: it stores DCC2
(MS-Cache v2) verifiers, salted with the user name and derived with 10,240
PBKDF2 iterations. Mimikatz reads them with `lsadump::cache`; they crack with
hashcat mode 2100, slowly, and cannot be passed to other hosts.

The OSCP notes (13.6) get this wrong in two ways: they extract "cached
credentials" with `sekurlsa::logonpasswords`, which reads LSASS memory, not
the cache, and crack the result with mode 1000 (NT). The second part of that
section, `sekurlsa::tickets`, lists Kerberos tickets in memory.

### LSASS memory

The Local Security Authority Subsystem (`lsass.exe`) keeps the material
needed for single sign-on for every interactive, service and RDP logon since
the last reboot. Mimikatz's `sekurlsa` module reads it from the live process
(`sekurlsa::logonpasswords` and the per-package commands) or from a dump file
(`sekurlsa::minidump <file>`). Both need `SeDebugPrivilege`, normally an
administrator.

The notes cover several ways of getting at it:

- **Mimikatz one-liners**: passing commands as arguments
  (`"privilege::debug" "<command>" "exit"`) for shells that cannot run the
  interactive console, redirecting output to a file, or launching it through
  Impacket's `psexec`/`wmiexec`. The notes spell the latter "vmiexec".
- **Dump, then parse elsewhere**: a small C# MiniDump program, or Task Manager's
  "Create dump file" on a host with a desktop, writes `lsass.dmp`;
  `sekurlsa::minidump` then parses it offline.
- **Meterpreter Kiwi**: the `kiwi` extension loads Mimikatz into a Meterpreter
  session and exposes commands such as `creds_all`, `creds_msv`,
  `lsa_dump_sam`, `lsa_dump_secrets` and `dcsync_ntlm`.
- **Invoke-Mimikatz**: a PowerShell reflective loader that runs Mimikatz in
  memory, downloaded and executed with `iex`. The OSEP notes chain
  `vault::cred /patch`, `lsadump::sam`, `sekurlsa::credman`,
  `sekurlsa::wdigest`, `sekurlsa::logonpasswords` and `lsadump::secrets` in
  one call.

WDigest, an old HTTP authentication package, kept plaintext passwords in
LSASS by default before Windows 8.1. Since KB2871997 the behaviour is
controlled by the `UseLogonCredential` registry value, and setting it to 1 on
a current system re-enables plaintext caching from the next logon, which is
why it is monitored.

### LSA protection and Credential Guard

**LSA protection** runs LSASS as a Protected Process Light (`RunAsPPL` = 1 in
`HKLM\SYSTEM\CurrentControlSet\Control\Lsa`). Non-protected processes,
including administrators' tools, can no longer open it for reading memory,
so `sekurlsa` commands fail. The OSEP notes bypass it by loading Mimikatz's
signed kernel driver (`!+`) and removing the protection flag from the LSASS
process (`!processprotect /process:lsass.exe /remove`). That needs
administrative rights and `SeLoadDriverPrivilege`, and a driver load is a
loud event; the UEFI-locked variant of LSA protection and Microsoft's
vulnerable driver blocklist make it harder.

**Credential Guard** moves NT hashes and Kerberos keys into an isolated
process (`LsaIso.exe`) protected by virtualization-based security. Code in the
normal kernel, including a malicious driver, cannot read them, so neither
dumping nor the PPL bypass recovers them. It does not protect local
accounts, passwords typed into a compromised host, or credentials stored by
applications.

### NTDS.dit and shadow copies

On a domain controller, `NTDS.dit` is open and locked by Active Directory.
The notes copy it from a Volume Shadow Copy: create a snapshot (with the
Windows SDK's `vshadow`), copy `ntds.dit` from the
`\\?\GLOBALROOT\Device\HarddiskVolumeShadowCopy<n>\` path, save the `SYSTEM`
hive, and parse both offline with `secretsdump -ntds ... -system ... LOCAL`.
`vssadmin list shadows` shows existing snapshots, and `mklink /d` can expose
one as a folder; the target path then needs a trailing backslash, which the
notes omit.

The notes also offer `lsadump::ntds` in Mimikatz for parsing the copy. No such
command exists in Mimikatz's `lsadump` module; offline parsing is done with
`secretsdump` or similar tools. Remote extraction without touching the disk
(DCSync) is covered on
[Active Directory credential access](../active-directory/credential-access.md).

### DPAPI and Credential Manager

DPAPI encrypts secrets with per-user master keys derived from the user's
password. Credential Manager and the Windows Vault use it to store saved
network, RDP and web credentials. Mimikatz decrypts them with
`dpapi::cred` once it has the master key (from LSASS with `sekurlsa::dpapi`,
or from the domain's DPAPI backup key), and `vault::cred` lists vault
entries, including the stored passwords of scheduled tasks that run as a
user. `cmdkey /list` shows which targets have saved credentials without
revealing them.

### Mimikatz commands in the notes

The notes' Mimikatz tables, checked against the module list in the Mimikatz
source:

| Command | What it does | Note on the source |
|---|---|---|
| `privilege::debug` | Enables `SeDebugPrivilege` in the current token | Needs an administrator |
| `token::elevate` | Impersonates a SYSTEM token | Listed under "no credentials required"; it still needs administrator rights |
| `lsadump::sam`, `lsadump::secrets`, `lsadump::cache`, `lsadump::trust` | SAM hashes, LSA secrets, DCC2 cache, trust keys | — |
| `sekurlsa::logonpasswords` | All credential packages from LSASS | — |
| `sekurlsa::msv`, `::wdigest`, `::kerberos`, `::tspkg`, `::ssp`, `::credman` | One credential package each (NTLM, WDigest, Kerberos, TsPkg, SSP, Credential Manager) | Listed in the notes as "cached credentials"; they read live LSASS memory, not the domain credential cache |
| `lsadump::sam /system:<file> /sam:<file>` | Reads SAM hashes from saved hive files instead of the live registry | Offline; same result as `secretsdump.py -sam -system LOCAL` |
| `privilege::list` | — | Listed in the OSEP notes; Mimikatz has no such command (the privilege module offers `debug`, `driver`, `security`, `tcb`, `backup`, `restore`, `sysenv`, `id` and `name`) |
| `lsadump::lsa /inject` | Reads account hashes from the LSA server process (on a DC, domain accounts) | Patches or injects into LSASS |
| `sekurlsa::pth` | Starts a process that authenticates with a supplied NT hash or AES key (overpass-the-hash) | See [NTLM](ntlm.md#pass-the-hash) |
| `sekurlsa::tickets /export` | Lists and exports **all** Kerberos tickets in LSASS | Source: "for a specific user" |
| `kerberos::ptt` | Injects a ticket into the current session | — |
| `kerberos::tgt` | Shows the current session's TGT through the Kerberos API | Source: "extracting TGT from LSASS memory" |
| `kerberos::golden` | Forges tickets: a TGT with the `krbtgt` key, or a service ticket with `/target` and `/service` and the service key | Source also lists `kerberos::silver`, which does not exist |
| `misc::skeleton` | Patches LSASS on a domain controller so every account also accepts a master password | Domain persistence; see Active Directory |
| `dpapi::cred` | Decrypts a Credential Manager file | — |
| `lsadump::ntds` | — | Does not exist |

## Relevant tools

| Tool | Use here |
|---|---|
| [Mimikatz](tool:mimikatz) | Reads every store above; also Kiwi and Invoke-Mimikatz |
| [secretsdump](tool:secretsdump) | Parses SAM, SECURITY and `NTDS.dit` offline, or remotely |
| [MiniDump](tool:minidump) | Writes an LSASS dump file for offline parsing |
| [NanoDump](tool:nanodump) / [lsassy](tool:lsassy) | Other LSASS dumping tools |
| [samdump2](tool:samdump2) | Legacy SAM parser (pre-Windows 7 formats) |
| [VShadow](tool:vshadow) | Creates shadow copies (Windows SDK) |
| [Metasploit Framework](tool:metasploit-framework) | Kiwi extension in Meterpreter |
| [Sysmon](tool:sysmon) | Logs process access to LSASS |

## Safe technical references

Check whether LSA protection is configured (1 or 2 = enabled; 2 means without
a UEFI lock):

```powershell class=administration
Get-ItemProperty -Path HKLM:\SYSTEM\CurrentControlSet\Control\Lsa -Name RunAsPPL -ErrorAction SilentlyContinue
```

Check whether Credential Guard is running (`1` in
`SecurityServicesRunning`):

```powershell class=administration
(Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard).SecurityServicesRunning
```

WDigest plaintext caching must be absent or 0:

```powershell class=administration
Get-ItemProperty -Path HKLM:\SYSTEM\CurrentControlSet\Control\SecurityProviders\WDigest -Name UseLogonCredential -ErrorAction SilentlyContinue
```

How many domain logons this host caches (default 10):

```powershell class=administration
Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon' -Name CachedLogonsCount
```

Which targets have saved credentials in Credential Manager (names only):

```cmd class=assessment
cmdkey /list
```

Existing shadow copies, which hold older copies of the hives and, on domain
controllers, of `NTDS.dit`:

```cmd class=administration
vssadmin list shadows
```

State of the attack surface reduction rule that blocks credential theft from
LSASS (`9e6c4e1f-7d60-472f-ba1a-a39ef669e4b2`); 1 = block, 2 = audit:

```powershell class=administration
$p = Get-MpPreference; $i = [array]::IndexOf($p.AttackSurfaceReductionRules_Ids, '9e6c4e1f-7d60-472f-ba1a-a39ef669e4b2'); if ($i -ge 0) { $p.AttackSurfaceReductionRules_Actions[$i] } else { 'not configured' }
```

A Sysmon rule group that records every process opening LSASS (event 10).
Tune it with exclusions for your security products before deploying:

```xml class=defensive
<Sysmon schemaversion="4.50">
  <EventFiltering>
    <RuleGroup name="LSASS access" groupRelation="or">
      <ProcessAccess onmatch="include">
        <TargetImage condition="end with">\lsass.exe</TargetImage>
      </ProcessAccess>
    </RuleGroup>
  </EventFiltering>
</Sysmon>
```

## Important parameters

| Item | Meaning |
|---|---|
| `RunAsPPL` (`HKLM\SYSTEM\CurrentControlSet\Control\Lsa`) | 1 = LSA protection with UEFI lock, 2 = without lock, absent or 0 = off |
| `UseLogonCredential` (`...\SecurityProviders\WDigest`) | 1 = WDigest keeps plaintext passwords in LSASS |
| `CachedLogonsCount` (`...\Winlogon`) | Number of cached domain logons, 0–50 |
| `LocalAccountTokenFilterPolicy` | Remote UAC filtering for local accounts (see [NTLM](ntlm.md#pass-the-hash)) |
| `secretsdump ... LOCAL` | Parse hive or `NTDS.dit` copies given with `-sam`, `-security`, `-system`, `-ntds` |
| `sekurlsa::minidump <file>` | Make Mimikatz read a dump file instead of the live process |

## Common mistakes

- Treating DCC2 cache entries as NT hashes: they need mode 2100 and cannot be
  passed.
- Using `samdump2` on current Windows and trusting its output.
- Looking for the SAM file outside `System32\config`.
- Assuming `token::elevate` needs no rights, or that `sekurlsa::tickets /export`
  targets one user.
- Leaving LSASS dump files, hive copies and `NTDS.dit` copies on hosts or
  shares after a test; they are the most sensitive files in the domain.
- Expecting the PPL bypass to defeat Credential Guard.

## Detection opportunities

| Activity | Signals |
|---|---|
| LSASS access | Sysmon 10 with `TargetImage` `lsass.exe` and read access (`GrantedAccess` such as `0x1010`, `0x1410`, `0x1FFFFF`) from unusual processes; Defender alerts; ASR rule events (1121/1122) |
| Dump files | New `.dmp` files, especially `lsass*.dmp`; `comsvcs.dll MiniDump` or `procdump` command lines |
| Hive copies | `reg save hklm\sam`, `hklm\security`, `hklm\system` in process creation logs (4688, Sysmon 1); hive files created outside `System32\config` (Sysmon 11) |
| Shadow copies | `vssadmin`, `vshadow`, `diskshadow`, `ntdsutil ... ifm` on domain controllers outside backup windows; `\\?\GLOBALROOT\Device\HarddiskVolumeShadowCopy` in command lines |
| PPL bypass | Driver load (Sysmon 6) and new kernel service (7045) for `mimidrv.sys` or other unexpected drivers |
| WDigest change | Registry write to `UseLogonCredential` (Sysmon 13) |
| Mimikatz itself | Command lines containing `sekurlsa::`, `lsadump::`, `privilege::debug`; PowerShell script block logging (4104) for Invoke-Mimikatz |

## Mitigation

- Enable LSA protection (with the UEFI lock where possible) and Credential
  Guard on all supported systems.
- Keep `UseLogonCredential` at 0 or absent, and alert on changes.
- Enable the ASR rule that blocks credential stealing from LSASS.
- Limit who is an administrator anywhere: every administrator can read
  everything above. Use tiered administration so domain administrators never
  log on to workstations or member servers.
- Put privileged accounts in Protected Users (no NTLM, no cached
  credentials, no delegation) and reduce `CachedLogonsCount` on servers.
- Use Windows LAPS so local administrator hashes differ on every host.
- Treat domain controllers, their backups and virtualization hosts as tier 0;
  `NTDS.dit` copies are equivalent to the domain.
- Remove `Windows.old` after upgrades and restrict access to shadow copies
  and backup shares.
