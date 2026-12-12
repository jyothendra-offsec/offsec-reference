---
title: Payloads and frameworks
description: How the Metasploit Framework, msfvenom and hand-built payloads fit together — staged and stageless payloads, bind and reverse connections, output formats, C#, C/C++, DLL and PowerShell payloads, reflective loading, web shells, shellcode encryption and "add administrator" payloads — with the telemetry each produces.
class: sensitive
status: unverified
related:
  - defense-evasion/index
  - defense-evasion/antivirus-and-edr
  - defense-evasion/process-injection
  - post-exploitation/shells
  - tunneling-and-pivoting/metasploit
  - web-security/file-upload
references:
  - metasploit-docs
  - msfvenom-docs
  - attack-t1587-001
  - attack-t1588-002
  - attack-t1059-001
  - attack-t1027
  - attack-t1620
  - attack-t1505-003
  - attack-t1071-001
  - ms-event-4720
  - ms-event-4732
  - ms-ps-logging
  - ms-amsi
---

## Overview

A payload is the code that runs on a target after initial access or
exploitation: usually a reverse shell or an agent that connects back to the
tester. The source notes generate payloads with msfvenom, manage sessions with
Metasploit, and hand-write payloads in C#, C/C++ and PowerShell when generated
ones are detected. This page describes the building blocks; payload source code
and generation commands are not reproduced.

## Purpose

- Understand payload types and formats well enough to read a finding or an
  incident.
- Know how Metasploit organises engagement data.
- Recognise each payload family in host and network telemetry.

## Technical explanation

### Metasploit Framework

Metasploit combines exploit, auxiliary and post-exploitation modules with
payloads and a handler that receives connections. The source's setup uses
its PostgreSQL database (`msfdb init`), workspaces to separate engagements
(`workspace -a <name>`), module search filtered by type
(`search type:auxiliary smb`), and the hosts and services tables, which can
fill a module's target list directly (`services -p 445 --rhosts`). The
handler (`exploit/multi/handler`) must use the same payload as the one
delivered.

### Payload anatomy

| Property | Options | Meaning |
|---|---|---|
| Direction | Reverse / bind | Target connects out to the tester / target listens for the tester |
| Staging | Staged (`windows/meterpreter/reverse_tcp`) / stageless (`windows/meterpreter_reverse_tcp`) | Small first stage downloads the rest / everything in one file |
| Type | Command shell / Meterpreter | Plain shell / Metasploit's in-memory agent with extensions |
| Transport | TCP, HTTP, HTTPS | HTTP(S) blends with web traffic and passes proxies |
| Architecture | x86 / x64 | Must match the process that runs it |

The path separator in the payload name is the visible difference between
staged (`/`) and stageless (`_`) payloads.

### Output formats

msfvenom writes the same payload in many containers. The source uses:
`exe` and `dll` (Windows binaries), `elf` (Linux), `ps1` and `psh` variants
(PowerShell), `hta-psh` (an HTML Application that runs PowerShell), `vbs`,
`aspx` and `war` (web), and `raw` or language arrays (`csharp`, `c`,
`vbapplication`) for embedding shellcode in custom loaders. msfvenom also
offers encoders (`-e`) and, in current versions, shellcode encryption
(`--encrypt`). Encoders were designed to remove bad characters, not to evade
antivirus.

The OSCP notes' payload table adds `asp` and `jsp` web formats, `macho` for
macOS, `js_le` (little-endian JavaScript shellcode), and command payloads for
Bash, Perl and Python (`cmd/unix/reverse_*`, written as `raw` scripts). It also
lists `windows/adduser`, which creates a local account rather than opening a
shell, and `windows/exec`, which runs one command. The bad-character entries
pair `-b` (bytes the shellcode must not contain) with the `x86/shikata_ga_nai`
and `x86/fnstenv_mov` encoders, which is the encoders' intended purpose.

### Hand-written payloads

The OSEP notes compile payloads themselves when generated ones are caught:

- **C# loaders** that decrypt XOR-encrypted shellcode and run it, or inject it
  into another process (see [Process injection](process-injection.md)).
- **C and C++ reverse shells** with the address compiled in, built on Linux
  with MinGW.
- **DLLs** for hijacking scenarios ([Services](../windows-security/services.md)).
- **"Add administrator" programs** (EXE and DLL, based on the public `adduser`
  project) that create a local administrator account when run with enough
  privilege.
- **PowerShell** reverse shells, obfuscated variants and Meterpreter stagers.

### Reflective loading

"Reflective one-liners" download a script or .NET assembly and run it from
memory (`Invoke-Expression` on downloaded text, or `Assembly.Load` on
downloaded bytes), optionally through the system proxy. Nothing is written to
disk, but AMSI scans the script or assembly at load time and PowerShell logs
the script block.

### Web shells

ASPX, JSP and PHP payloads run inside a web server after an upload or file
write. The OSEP ASPX variant carries encrypted shellcode and starts it inside
the IIS worker process (`w3wp.exe`). Delivery is covered in
[File upload](../web-security/file-upload.md).

### Shellcode encryption utilities

The OSEP notes use small helper programs (an XOR "GUI encryptor", a Caesar
encoder and encryptors for raw `.bin` and Meterpreter shellcode) and
`ps_encoder.py` for PowerShell `-EncodedCommand` strings. They change the
file's appearance only; see [Antivirus and EDR](antivirus-and-edr.md). The
XOR encryptor is referenced to the author's OSEP repository, which is not
linked in the source text, so it is not identified here.

## Relevant tools

| Tool | Use here |
|---|---|
| [Metasploit Framework](tool:metasploit-framework) | Modules, handlers and session management (listed without usage) |
| [msfvenom](tool:msfvenom) | Payload generation and formatting (listed without usage) |
| [MinGW-w64](tool:mingw-w64) | Cross-compiles C and C++ payloads for Windows on Linux |
| [Donut](tool:donut) | Converts .NET assemblies and PE files to shellcode (listed without usage) |
| [adduser](tool:adduser) | Local administrator creation program (listed without usage) |
| [ps_encoder](tool:ps_encoder) | PowerShell encoder (listed without usage) |
| [powercat](tool:powercat) | PowerShell reverse shell (listed without usage) |

## Safe technical references

List the output formats and encryption options the installed msfvenom
supports, for example when reading a report that names one:

```bash class=assessment
msfvenom --list formats
```

```bash class=assessment
msfvenom --list encrypt
```

Find local accounts created recently on a Windows host, which "add
administrator" payloads leave behind:

```powershell class=defensive
Get-LocalUser | Where-Object { $_.Enabled } | Select-Object Name, Enabled, PasswordLastSet, LastLogon
```

```powershell class=defensive
Get-LocalGroupMember -Group Administrators
```

## Important parameters

| Element | What it tells a defender |
|---|---|
| Staged payload | Two network events: a small first connection, then a large download of the second stage |
| HTTP(S) transport | Periodic beacons with a fixed user agent; the source sets a Chrome user agent string |
| `hta-psh` format | `mshta.exe` starting `powershell.exe` with an encoded command |
| C# loader | Unsigned .NET executable allocating executable memory |
| Add-administrator payload | Events 4720 and 4732 from an unexpected parent process |

## Common mistakes

- The source's table builds a Linux reverse shell with `RHOST=`. Reverse
  payloads need `LHOST` (the address the target connects to); `RHOST` is not
  used when generating bind payloads either, which only need `LPORT`.
- Mixing staged payloads with a handler or listener set for stageless ones (or
  netcat). A staged Meterpreter payload needs `multi/handler` with the same
  payload name.
- Architecture mismatches: an x64 payload injected into a 32-bit Office
  process fails silently.
- Leaving created administrator accounts after the test. Record and remove
  them, and report them in the cleanup section.

## Detection opportunities

- New executables or DLLs in user-writable folders followed by outbound
  connections (Sysmon events 1, 3 and 11).
- Meterpreter-style behaviour: process injection, named-pipe impersonation,
  reflective DLL loading (EDR rules).
- PowerShell download cradles and `Assembly.Load` of downloaded bytes in
  script-block logs (event 4104); AMSI detections.
- `w3wp.exe`, `java.exe` or `php-cgi.exe` starting shells (web shells).
- Events 4720 and 4732 for accounts created outside the normal process.

## Mitigation

- Application control (App Control for Business, AppLocker) so unsigned
  executables, DLLs and scripts cannot run from user-writable paths.
- Egress filtering through an authenticating proxy; block direct outbound TCP
  from servers.
- Keep AMSI, script-block logging and attack surface reduction rules on.
- Restrict local administrator rights so add-administrator payloads fail, and
  use LAPS for the built-in account.
- Monitor web roots and web server process trees.
