---
title: Malicious Office and LibreOffice documents
description: How macro documents run code — VBA auto-execution entry points, download cradles and encoded commands, string obfuscation, Win32 API shellcode runners, LibreOffice Basic macros — and how Mark of the Web, macro policies, attack surface reduction rules and olevba stop and detect them.
class: sensitive
status: unverified
related:
  - initial-access/index
  - initial-access/phishing-and-email
  - initial-access/script-and-shortcut-files
  - defense-evasion/process-injection
  - defense-evasion/antivirus-and-edr
  - defense-evasion/payloads-and-frameworks
references:
  - attack-t1566-001
  - attack-t1204-002
  - attack-t1059-005
  - attack-t1059-001
  - attack-t1027
  - attack-t1106
  - attack-t1105
  - ms-internet-macros
  - ms-asr-rules
  - ms-amsi
  - ms-ps-logging
  - oletools
---

## Overview

Office documents can carry macros: VBA code in Microsoft Office, Basic code in
LibreOffice. A macro that runs when the document opens can start programs,
download files or call Windows APIs directly. The source notes cover the
whole range, from a macro that launches PowerShell to VBA that decrypts
shellcode and runs it in memory. This page explains how those work and how
current defaults and controls stop them.

## Purpose

- Understand macro auto-execution and the common payload patterns.
- Know which defaults (Mark of the Web, macro blocking) stop them and how to
  confirm they are on.
- Analyse a suspicious document safely and detect execution.

## Technical explanation

### Auto-execution entry points

VBA runs a procedure automatically when the document opens if it has a
reserved name. The source uses both `AutoOpen` (Word's legacy auto macro) and
`Document_Open` (the document object's event), each calling the same
procedure, so the macro fires in either case. Excel uses `Workbook_Open` and
`Auto_Open`. The document must be saved in a macro-enabled format (`.docm`,
`.doc`, `.xlsm`); `.docx` cannot hold macros.

### Download cradles and encoded commands

The simplest payload starts PowerShell with a one-line *download cradle*: a
command that fetches a script from a web server and runs it in memory, such as
the `powercat` reverse shell in the source. To avoid quoting problems and
simple string matches, the command is Base64-encoded for PowerShell's
`-EncodedCommand` parameter (which expects UTF-16LE text) and split into short
chunks that the macro concatenates, because the VBA editor limits line
length. These steps hide the command from a casual reader, not from logging:
PowerShell decodes it before running, and script-block logging records the
decoded text.

### Obfuscation against signatures

The source's "advanced" variants split keywords such as `powershell` into
concatenated fragments and avoid naming PowerShell directly, so static
signatures on the document do not match. Tools such as olevba decode many of
these constructs, and behaviour-based controls (attack surface reduction
rules, AMSI for VBA) act on what the macro does rather than how it is
written.

### Shellcode runners in VBA

The OSEP notes go further: VBA declares Win32 functions and uses them to
allocate executable memory, copy shellcode into it and start a thread, all
inside the Office process. Variants encrypt the shellcode (Caesar shift or
XOR) so it is not visible in the file, stage a PowerShell script that does the
same, or inject into another process such as `notepad.exe`, including process
hollowing ([Process injection](../defense-evasion/process-injection.md)). The
notes report that a PowerShell stager passed Windows Defender in the lab but
failed when AMSI was active.

### LibreOffice macros

LibreOffice Basic has a `Shell` function and document events (such as
"Open Document") that can be bound to a macro. The source builds an `.odt`
for a Linux target that downloads and runs a shell script, and an `.ods` for
Windows that runs a Base64-encoded PowerShell command produced by msfvenom's
`hta-psh` format. LibreOffice's default macro security ("High") only runs
signed macros from trusted sources, so the source has the user lower it,
which a real target would have to be persuaded to do.

## Relevant tools

| Tool | Use here |
|---|---|
| [oletools](tool:oletools) | `olevba` and `mraptor` analyse macros without running them |
| [msfvenom](tool:msfvenom) | Payload generator the source uses for shellcode and `hta-psh` (listed without usage) |
| [powercat](tool:powercat) | Reverse shell loaded by the source's cradles (listed without usage) |
| [ps_encoder](tool:ps_encoder) | Encodes PowerShell for `-EncodedCommand` (listed without usage) |
| [Python HTTP server](tool:python-http-server) | Hosts the next stage in the source's lab setup |

## Safe technical references

Analyse a suspicious document's macros without opening it in Office (run in an
isolated analysis machine):

```bash class=defensive
olevba -a <file>
```

```bash class=defensive
mraptor <file>
```

Show which attack surface reduction rules are configured on a Windows host and
their modes (0 off, 1 block, 2 audit, 6 warn):

```powershell class=defensive
Get-MpPreference | Select-Object -ExpandProperty AttackSurfaceReductionRules_Ids
```

```powershell class=defensive
Get-MpPreference | Select-Object -ExpandProperty AttackSurfaceReductionRules_Actions
```

Check whether the Group Policy that blocks macros in files from the internet
is set for Word (`1` means blocked; repeat for `Excel` and `PowerPoint`). No
value means the Office default applies:

```powershell class=defensive
Get-ItemProperty -Path 'HKCU:\Software\Policies\Microsoft\Office\16.0\Word\Security' -Name blockcontentexecutionfrominternet -ErrorAction SilentlyContinue
```

Decode a captured `-EncodedCommand` value to read it (it is UTF-16LE):

```powershell class=defensive
[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String('<base64-value>'))
```

## Important parameters

| Control | Setting | Effect |
|---|---|---|
| Office macros from the internet | Blocked (default in Microsoft 365 Apps since 2022) | Files with Mark of the Web cannot run macros, even if the user clicks "Enable" |
| ASR: Block all Office applications from creating child processes | `d4f940ab-401b-4efc-aadc-ad5f3c50688a` | Stops macros starting `powershell.exe` or `cmd.exe` |
| ASR: Block Win32 API calls from Office macros | `92e97fa1-2edf-4476-bdd6-9dd0b4dddc7b` | Stops VBA shellcode runners |
| ASR: Block Office applications from injecting code into other processes | `75668c1f-73b5-4cf0-bb93-3ecf5cb7cc84` | Stops injection and hollowing from Office |
| LibreOffice macro security | High or Very High | Only signed macros from trusted sources or locations run |

## Common mistakes

- Saving a macro document as `.docx`; the macros are dropped.
- The source says `-nop` makes PowerShell non-interactive. It means
  `-NoProfile`; `-NonInteractive` (`-noni`) is a different parameter.
- Encoding with UTF-8 for `-EncodedCommand`. PowerShell expects UTF-16LE
  (`[Text.Encoding]::Unicode`), as the source's first encoder correctly uses.
- Following a Windows exploit with a Linux shell-upgrade command, as one of
  the source's post-exploitation lists does; `pty.spawn` applies to Linux
  targets only.
- Assuming that a lab bypass of one antivirus product generalises. AMSI, ASR
  and EDR behaviour monitoring see the same actions however the file is
  written.

## Detection opportunities

- `WINWORD.EXE`, `EXCEL.EXE` or `soffice.bin` starting `cmd.exe`,
  `powershell.exe`, `bash` or `wget` (Sysmon event 1, Windows 4688, auditd).
- PowerShell `-EncodedCommand` or `-enc` in command lines; script-block logging
  (event 4104) records the decoded script.
- Office processes loading `vbe7.dll` and then making outbound connections, or
  allocating executable memory (EDR telemetry).
- ASR audit and block events (Defender event IDs 1121 and 1122) and AMSI
  detections for VBA.
- Mail gateways flagging macro-enabled attachments; `mraptor` as a gateway
  filter.

## Mitigation

- Keep Office's block on macros from the internet; allow macros only from
  trusted locations or with trusted signatures.
- Enable the Office-related ASR rules in block mode after an audit period.
- Use App Control or AppLocker so documents cannot launch unapproved
  programs, and keep PowerShell script-block logging on.
- Set LibreOffice macro security to High or Very High through policy.
- Block macro-enabled attachments from external senders at the mail gateway.
