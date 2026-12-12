---
title: Process injection and in-memory execution
description: How shellcode runs in memory — self-injection from PowerShell, VBA and C#, classic remote-thread injection, section mapping, APC queuing, process hollowing and remote loading — mapped to the Windows API calls and telemetry (Sysmon 8, 10, 25, EDR memory scans) defenders use to catch them.
class: sensitive
status: unverified
related:
  - defense-evasion/index
  - defense-evasion/antivirus-and-edr
  - defense-evasion/payloads-and-frameworks
  - initial-access/malicious-documents
  - windows-security/privileges-and-tokens
references:
  - attack-t1055
  - attack-t1055-001
  - attack-t1055-002
  - attack-t1055-004
  - attack-t1055-012
  - attack-t1106
  - attack-t1620
  - ms-sysmon
  - ms-asr-rules
  - ms-memory-integrity
  - ms-app-control
  - pe-sieve
---

## Overview

Process injection runs code inside another process's memory. Attackers use it
to avoid creating a suspicious new process, to inherit the target process's
identity and network permissions, and to keep payloads off disk. The source
notes implement most of the common variants in PowerShell, VBA and C#. Each
variant is a fixed sequence of Windows API calls, which is exactly what EDR
products and Sysmon watch.

## Purpose

- Recognise the injection variants named in the source.
- Know which API calls and events each one produces.
- Configure telemetry and controls that detect or prevent them.

## Technical explanation

### Self-injection and in-memory execution

The simplest form runs shellcode inside the current process: allocate memory
that is writable and executable, copy the shellcode in, and start a thread at
it. The OSCP notes do this from PowerShell by compiling a small C# wrapper for
the Win32 functions at run time (`Add-Type`); the OSEP notes do it from VBA
macros and from C# loaders that first decrypt the shellcode. The process
running the code is the one the user started (PowerShell, Word or the loader).

### Variants in the source

| Variant (source section) | Idea | API sequence monitored by EDR |
|---|---|---|
| Classic remote injection (OSEP 5.2.3, NativeProcInjection 5.3.4) | Write shellcode into another process and start a thread there | `OpenProcess`/`NtOpenProcess` → `VirtualAllocEx`/`NtAllocateVirtualMemory` → `WriteProcessMemory`/`NtWriteVirtualMemory` → `CreateRemoteThread`/`NtCreateThreadEx` |
| Section mapping (NtMapInjection 5.3.5) | Share a memory section between processes instead of writing across them | `NtCreateSection` → `NtMapViewOfSection` (local, then remote) → remote thread |
| APC queuing (NtQueueApc 5.3.6) | Queue the shellcode as an asynchronous procedure call on a thread of a new, suspended process | `CreateProcess` (suspended) → allocate and write → `NtQueueApcThread` → `NtResumeThread` |
| Entry-point overwrite (5.3.3) | Start a benign process suspended and overwrite its entry point | `CreateProcess` (suspended) → `ZwQueryInformationProcess` (PEB) → `ReadProcessMemory` → `WriteProcessMemory` → `ResumeThread` |
| Process hollowing (5.3.7, VBA 5.1.10, Shellcode Hollower 5.3.10) | Unmap the original image of a suspended process and replace it | `CreateProcess` (suspended) → `NtUnmapViewOfSection` → `VirtualAllocEx` → `WriteProcessMemory` → `SetThreadContext` → `ResumeThread` |
| Remote loading (TryHarder 5.3.8, Shellcode Inject 5.3.11) | Download shellcode or an executable at run time and load it in memory | Web request from the loader → in-memory allocation → `Assembly.Load` or one of the above |

The OSEP notes credit the TryHarder technique to Sektor7, ported to C# by
"saulgoodman".

### Why injection still gets caught

Injection moves code but cannot hide the actions above. Cross-process handle
requests with write access, executable memory that is not backed by a file on
disk, threads starting at such addresses, and a process image in memory that
does not match its file on disk are all observable. Kernel callbacks and the
Microsoft-Windows-Threat-Intelligence ETW provider give EDR products these
events, and memory scanners look for them after the fact.

## Relevant tools

| Tool | Use here |
|---|---|
| [Process Monitor](tool:process-monitor) | Observe process and thread activity in a lab |
| [PayloadInResources](tool:payloadinresources) | Injection proof of concept named in the source (listed without usage) |
| [Donut](tool:donut) | Converts assemblies to shellcode for injection (listed without usage) |
| [Sysmon](tool:sysmon) | Records remote threads, process access and tampering (below) |
| PE-sieve | Open-source scanner that finds injected and hollowed code in running processes (see references) |

## Safe technical references

A Sysmon configuration fragment that records the events injection produces.
Merge it into a full configuration rather than using it alone; tune
`ProcessAccess` exclusions for legitimate security software:

```xml class=defensive
<Sysmon schemaversion="4.50">
  <EventFiltering>
    <RuleGroup name="remote-threads" groupRelation="or">
      <CreateRemoteThread onmatch="exclude" />
    </RuleGroup>
    <RuleGroup name="process-access" groupRelation="or">
      <ProcessAccess onmatch="include">
        <GrantedAccess condition="is">0x1F0FFF</GrantedAccess>
        <GrantedAccess condition="is">0x1FFFFF</GrantedAccess>
      </ProcessAccess>
    </RuleGroup>
    <RuleGroup name="process-tampering" groupRelation="or">
      <ProcessTampering onmatch="exclude" />
    </RuleGroup>
  </EventFiltering>
</Sysmon>
```

An empty `exclude` rule logs every event of that type: event 8 for remote
threads and event 25 for process tampering (image replaced or hollowed).
`ProcessAccess` (event 10) is limited here to full-access handle requests,
because logging all of them is very noisy.

Apply a configuration to an installed Sysmon (run as administrator; use `-i`
instead of `-c` to install Sysmon with the configuration):

```powershell class=defensive
sysmon64.exe -c <config-file>
```

## Important parameters

| Telemetry | What it shows |
|---|---|
| Sysmon 8 CreateRemoteThread | Source and target process and start address of a remote thread |
| Sysmon 10 ProcessAccess | Handle requests to other processes with the access mask |
| Sysmon 25 ProcessTampering | Image of a process changed in memory (hollowing, herpaderping) |
| Sysmon 7 ImageLoad | `clr.dll` loaded into unusual processes (in-memory .NET) |
| EDR memory scan | Executable private memory regions without a backing file |

## Common mistakes

- Injecting into a process of a different architecture or integrity level;
  the call fails or the target crashes, which is visible to users.
- Choosing a target such as `notepad.exe` that does not normally make network
  connections; the connection itself becomes the indicator.
- Assuming the "native" `Nt*` functions are invisible. EDR products that hook
  user-mode APIs can be bypassed that way, but kernel callbacks and ETW still
  report the actions.
- Leaving suspended or hollowed processes running after a test.

## Detection opportunities

- Sysmon events 8, 10 (with write or full access masks) and 25.
- Processes started suspended by Office, script hosts or unsigned binaries,
  followed by `ResumeThread`.
- Network connections from processes that never normally connect
  (`notepad.exe`, `svchost.exe` started without service parameters).
- Executable, private, unbacked memory found by EDR or by PE-sieve during
  incident response.

## Mitigation

- Attack surface reduction rule "Block Office applications from injecting
  code into other processes" (`75668c1f-73b5-4cf0-bb93-3ecf5cb7cc84`).
- App Control so unsigned loaders and scripts cannot run.
- Protected Process Light for sensitive processes (LSASS) and memory integrity
  (HVCI).
- EDR with kernel telemetry and memory scanning, and central collection of
  Sysmon events.
