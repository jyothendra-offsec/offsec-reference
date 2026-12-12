---
title: Antivirus and EDR
description: How antivirus and EDR detect malicious code — signatures, emulation, AMSI, behaviour and memory scanning — what the source's evasion approaches (encoding, encryption, Shellter, Veil, sandbox checks) target, read-only checks of a host's defenses, and how tamper protection and telemetry keep detection working.
class: sensitive
status: unverified
related:
  - defense-evasion/index
  - defense-evasion/payloads-and-frameworks
  - defense-evasion/process-injection
  - defense-evasion/security-control-bypass
  - windows-security/enumeration
references:
  - attack-t1027
  - attack-t1027-002
  - attack-t1497
  - attack-t1562-001
  - ms-amsi
  - ms-get-mpcomputerstatus
  - ms-tamper-protection
  - ms-defender-events
  - ms-asr-rules
  - ms-ps-logging
  - ms-memory-integrity
  - ms-sysmon
  - eicar
---

## Overview

Endpoint protection works in layers. Antivirus matches files and memory
against signatures and heuristics; the Antimalware Scan Interface (AMSI) lets
it inspect scripts after they are decoded; endpoint detection and response
(EDR) records process, file, registry and network activity and flags
suspicious behaviour. Evasion techniques target one layer at a time, which is
why layered controls hold up better than any single product.

## Purpose

- Understand what each detection layer sees.
- Know what the source's evasion approaches change, and which layer still
  catches them.
- Check a host's protection state without changing it.

## Technical explanation

### Detection layers

| Layer | What it inspects | Typical blind spot |
|---|---|---|
| Static signatures | Byte patterns and hashes of files on disk | Re-encoded or encrypted payloads |
| Heuristics and emulation | Behaviour of a file in a short emulated run | Payloads that wait or check their environment first |
| AMSI | Script content (PowerShell, JScript, VBA, .NET assemblies loaded from memory) after decoding | Processes where AMSI is tampered with or not loaded |
| Behaviour monitoring | Process trees, API sequences, registry and file changes | Activity that looks like normal administration |
| Memory scanning | Executable memory regions, injected code | Code that is encrypted until shortly before it runs |
| Cloud reputation | File prevalence, signer, first-seen time | Payloads built per target |

### Encoding and encryption

Most of the source's payloads XOR- or Caesar-encrypt shellcode and decrypt it
at run time, so no static signature matches the file. This defeats only the
first layer: the decrypted code still has to run, and AMSI, behaviour
monitoring and memory scanning observe it then. Encoding (Base64) hides
nothing from tools that decode it.

### Binary modification: Shellter and Veil

Shellter inserts shellcode into a legitimate Windows executable,
redirecting its execution flow so that the host program's code surrounds the
payload. Veil generated payloads in several languages aimed at evading
antivirus; it is no longer maintained. The source installs Shellter with Wine
and pairs it with a Metasploit listener. Both change what a file looks like,
not what it does at run time.

### Sandbox and emulation checks

The OSEP notes add a "sleeper": the program sleeps and checks that the time
actually passed before doing anything, because emulators often skip sleeps.
The PayloadInResources proof of concept checks its own file name for the same
reason. These checks are themselves suspicious behaviour, and full-system
sandboxes that let time pass are not fooled.

### Disabling protection

With administrator rights, the source turns off Microsoft Defender's
real-time protection and removes LSA protection for Mimikatz
([Security control bypass](security-control-bypass.md)). Tamper protection
blocks changes to Defender settings even by administrators, and both actions
generate events that should trigger an immediate response.

## Relevant tools

| Tool | Use here |
|---|---|
| [Shellter](tool:shellter) | PE-infecting shellcode injector (listed without usage) |
| [Veil](tool:veil) | Unmaintained evasion framework (listed without usage) |
| [PayloadInResources](tool:payloadinresources) | Sandbox-check and resource-stored payload proof of concept (listed without usage) |
| [Invoke-Obfuscation](tool:invoke-obfuscation) | PowerShell obfuscator; useful for testing detections |

## Safe technical references

Show whether Microsoft Defender is running, in which mode, and whether tamper
protection is on:

```powershell class=defensive
Get-MpComputerStatus | Select-Object AMRunningMode, AntivirusEnabled, RealTimeProtectionEnabled, IsTamperProtected, AntivirusSignatureLastUpdated
```

List the AMSI providers registered on the host (each is a security product
that receives script content):

```powershell class=defensive
Get-ChildItem -Path 'HKLM:\SOFTWARE\Microsoft\AMSI\Providers' -ErrorAction SilentlyContinue
```

Check that AMSI is loaded in running PowerShell processes (listing another
user's process modules needs administrator rights):

```powershell class=defensive
Get-Process -Name powershell | ForEach-Object { $_.Modules | Where-Object { $_.ModuleName -eq 'amsi.dll' } }
```

Show virtualization-based security, memory integrity (HVCI) and Credential
Guard status:

```powershell class=defensive
Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard | Select-Object VirtualizationBasedSecurityStatus, SecurityServicesRunning
```

Confirm that real-time protection detects a known-harmless sample by saving
the EICAR test file in a folder Defender scans; Defender should remove it and
log event 1116. Use only the file from the EICAR website.

## Important parameters

| Property or setting | Meaning |
|---|---|
| `AMRunningMode` | `Normal`, `Passive` (another antivirus is primary), `EDR Block Mode`, or a side-by-side passive mode |
| `RealTimeProtectionEnabled` | Whether on-access scanning is on |
| `IsTamperProtected` | Whether tamper protection blocks setting changes |
| `SecurityServicesRunning` (Win32_DeviceGuard) | `1` Credential Guard, `2` memory integrity (HVCI) running |
| Defender event 5001 | Real-time protection disabled |
| Defender event 5007 | Configuration changed |
| Defender event 5013 | Tamper protection blocked a change |
| Defender events 1116 / 1117 | Malware detected / action taken |

## Common mistakes

- Treating "not detected on upload to a scanner" as "not detected on the
  host". Behaviour and memory layers only act at run time.
- Testing evasion against the default Defender configuration and assuming the
  client's EDR behaves the same.
- Disabling a client's protection during a test without explicit approval and
  a plan to restore it; the host stays exposed if the test ends early.
- Uploading client-specific payloads to public multi-scanner sites, which
  share samples with vendors and the public.

## Detection opportunities

- Defender events 5001, 5007 and 5013; EDR alerts for AMSI or ETW tampering.
- AMSI detections and PowerShell script-block logging (event 4104) for
  decoded script content.
- Processes that sleep, check their name or environment, then allocate
  executable memory (EDR behaviour rules).
- Unsigned or newly seen executables with high-entropy sections or resources.
- Sysmon events 8 (remote thread), 10 (process access) and 25 (process
  tampering) for the injection that usually follows.

## Mitigation

- Enable tamper protection and manage Defender centrally.
- Keep cloud-delivered protection and automatic sample submission on, within
  the organisation's data policy.
- Enable attack surface reduction rules and memory integrity (HVCI).
- Use App Control so unknown executables cannot run at all.
- Collect process, AMSI and script-block telemetry centrally and alert on
  protection changes.
