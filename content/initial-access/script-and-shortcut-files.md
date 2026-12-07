---
title: Script, HTA, shortcut and library files
description: How Windows library files and WebDAV shares, shortcut (.lnk) files, JScript and VBScript run by Windows Script Host, HTML Applications run by mshta, DotNetToJScript and SuperSharpShooter loaders, and InstallUtil-hosted PowerShell are used for initial access — with detection, file-association and App Control mitigations.
class: sensitive
status: unverified
related:
  - initial-access/index
  - initial-access/phishing-and-email
  - initial-access/malicious-documents
  - defense-evasion/security-control-bypass
  - defense-evasion/payloads-and-frameworks
  - post-exploitation/file-transfer
references:
  - attack-t1204-002
  - attack-t1204-001
  - attack-t1059-007
  - attack-t1059-005
  - attack-t1218
  - attack-t1218-005
  - attack-t1218-004
  - attack-t1620
  - ms-library-description
  - ms-asr-rules
  - ms-appcontrol-bypass-list
  - ms-ps-language-modes
  - lolbas
  - wsgidav
---

## Overview

Several Windows file types run code when a user opens them, without Office:
shortcuts (`.lnk`), Windows Script Host files (`.js`, `.vbs`), HTML
Applications (`.hta`), and library or search-connector files that point
Explorer at a remote share. The source notes use these to deliver PowerShell
download cradles and in-memory .NET loaders, often through a WebDAV share so
that the user sees an ordinary-looking folder.

## Purpose

- Understand which Windows components execute each file type.
- Recognise the loader techniques named in the source.
- Detect execution and remove the file types from users' reach.

## Technical explanation

### Library files and WebDAV shares

A `.library-ms` file is XML that describes a Windows library (like
"Documents"). Its `simpleLocation` URL can point to a WebDAV server, so opening
the file shows the remote folder in Explorer as if it were local. The source
hosts a WebDAV share with WsgiDAV, sends the library file by e-mail, and places
a shortcut inside the share; the user double-clicks what looks like a local
file. The source also maps the share directly with `net use` and the
`DavWWWRoot` path. Windows reaches WebDAV through the WebClient service over
HTTP, so this works even where SMB to the internet is blocked.

### Shortcut files

A `.lnk` file stores a target program and its arguments. The source's
shortcut runs `powershell.exe` with a download cradle that loads `powercat`
and connects back. The user sees only the shortcut's name and icon, which can
be set to look like a document.

### JScript and VBScript

Windows Script Host (`wscript.exe`, `cscript.exe`) runs `.js` and `.vbs` files
with full access to COM objects such as `WScript.Shell`, which can start any
program. The source shows a JScript dropper that only downloads an executable,
script embedded in an HTML page and evaluated with `eval`, and the same
command split into fragments to avoid signature matches.

### In-memory .NET loaders

DotNetToJScript (James Forshaw) turns a .NET assembly into JScript or VBScript
that deserializes and runs the assembly from memory, so no executable is
written to disk. SuperSharpShooter, based on SharpShooter, generates such
loaders with extra options. The OSEP notes build both, with a Meterpreter
payload inside the assembly. The source links a fork of SuperSharpShooter
(ScriptIdiot); the registry points to the original project.

### HTML Applications

An `.hta` file is HTML with script, run by `mshta.exe` outside the browser
sandbox with the user's full rights. The OSEP notes wrap JScript loaders in an
HTA and deliver it as a link or shortcut that calls `mshta.exe` with a URL, so
the file never needs to be saved first.

### InstallUtil-hosted PowerShell

One OSEP technique compiles a .NET program whose uninstall routine starts a
PowerShell runspace, then runs it with the signed `InstallUtil.exe` from the
.NET Framework. On hosts where AppLocker allows Microsoft-signed binaries,
this runs code AppLocker would otherwise block, and the custom runspace is not
subject to Constrained Language Mode. The concept is covered in
[Security control bypass](../defense-evasion/security-control-bypass.md).

## Relevant tools

| Tool | Use here |
|---|---|
| [WsgiDAV](tool:wsgidav) | WebDAV server the source uses to host library contents |
| [DotNetToJScript](tool:dotnettojscript) | .NET-to-script loader generator (listed without usage) |
| [SuperSharpShooter](tool:supersharpshooter) | Script and HTA payload generator (listed without usage) |
| [powercat](tool:powercat) | Reverse shell loaded by the source's shortcuts (listed without usage) |
| [msfvenom](tool:msfvenom) | Generates HTA and other payload formats (listed without usage) |

## Safe technical references

Read a shortcut's target and arguments without opening it (PowerShell on
Windows):

```powershell class=defensive
$lnk = (New-Object -ComObject WScript.Shell).CreateShortcut('<file>.lnk'); $lnk.TargetPath; $lnk.Arguments
```

List the locations a library or search-connector file points to:

```powershell class=defensive
Select-Xml -Path '<file>.library-ms' -XPath '//*[local-name()="url"]' | ForEach-Object { $_.Node.InnerText }
```

Check whether the WebClient service (needed for WebDAV) is present and how it
starts:

```powershell class=defensive
Get-Service -Name WebClient -ErrorAction SilentlyContinue | Select-Object Name, Status, StartType
```

Check whether Windows Script Host has been disabled for the machine (`0`
means disabled; no value means enabled):

```powershell class=defensive
Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows Script Host\Settings' -Name Enabled -ErrorAction SilentlyContinue
```

## Important parameters

| Control | Setting | Effect |
|---|---|---|
| File associations for `.js`, `.jse`, `.vbs`, `.vbe`, `.wsf`, `.hta` | Open with Notepad (Group Policy preferences) | Double-click shows the script instead of running it |
| Windows Script Host | `Enabled = 0` under `HKLM\SOFTWARE\Microsoft\Windows Script Host\Settings` | WSH refuses to run scripts |
| ASR: Block JavaScript or VBScript from launching downloaded executable content | `d3e037e1-3eb8-44c8-a917-57927947596d` | Stops script droppers |
| ASR: Block execution of potentially obfuscated scripts | `5beb7efe-fd9a-4556-801d-275e5ffc04cc` | Stops fragmented and encoded script |
| ASR: Block executable content from email client and webmail | `be9ba2d9-53ea-4cdc-84e5-9b1eeee46550` | Blocks scripts and executables opened from mail |
| App Control / AppLocker deny rules | `mshta.exe`, `InstallUtil.exe`, `wscript.exe`, `cscript.exe` for standard users | Removes the proxy-execution binaries |

## Common mistakes

- Expecting WebDAV delivery to work when the WebClient service is absent
  (Windows Server without the WebDAV feature) or disabled.
- Testing HTA and script delivery only against antivirus. App Control and
  ASR rules stop the launcher regardless of the payload.
- Leaving test WebDAV shares open read-write and anonymous after the test;
  WsgiDAV publishes read-write by default.
- Assuming the `.lnk` arguments are hidden. They are visible in the file's
  properties and in process command lines.

## Detection opportunities

- Process trees: `explorer.exe` → `mshta.exe`, `wscript.exe` or `cscript.exe`
  → `powershell.exe`; `mshta.exe` with an `http` URL argument.
- `InstallUtil.exe` run from a user's folder or with `/U` against an unexpected
  assembly.
- WebClient service starting on a workstation, `rundll32.exe` loading
  `davclnt.dll`, and outbound HTTP `PROPFIND` requests to internet hosts.
- `.library-ms`, `.searchConnector-ms`, `.lnk`, `.hta` or `.js` files arriving
  by mail or download (Mark of the Web zone identifier 3).
- `clr.dll` loaded into `wscript.exe` or `mshta.exe` (DotNetToJScript-style
  loaders) in Sysmon image-load events (event 7).

## Mitigation

- Re-associate script and HTA extensions with Notepad, and disable Windows
  Script Host where it is not needed.
- Block `mshta.exe`, `InstallUtil.exe` and other proxy-execution binaries for
  standard users with App Control or AppLocker, following Microsoft's
  recommended block list.
- Enable the script and e-mail ASR rules.
- Block `.lnk`, `.library-ms`, `.hta`, `.js` and `.vbs` attachments at the mail
  gateway, and outbound WebDAV to the internet at the proxy.
- Disable the WebClient service where WebDAV is not used.
