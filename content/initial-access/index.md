---
title: Initial access
description: Client-side initial access as covered in the source notes — phishing delivery, macro documents, script, HTA, shortcut and library files — with the detection themes and controls that matter most.
class: sensitive
---

Initial access is how a tester first runs code inside the target network when
no exposed service is vulnerable. In the source notes this means client-side
attacks: a user opens something that was delivered to them. These pages
explain the mechanisms and focus on what defenders see and can block.
Payload code and delivery steps from the source are not reproduced.

> [!IMPORTANT]
> Phishing and client-side tests involve people who did not consent
> individually. They need written approval that names the target users, the
> pretext and how any captured data is handled.

## Pages

| Page | Covers |
|---|---|
| [Phishing and e-mail delivery](phishing-and-email.md) | Swaks and sendEmail, priority headers, callback documents, SPF, DKIM and DMARC |
| [Malicious documents](malicious-documents.md) | VBA and LibreOffice macros, download cradles, encoded commands, VBA shellcode runners |
| [Script, HTA, shortcut and library files](script-and-shortcut-files.md) | `.library-ms` and WebDAV, `.lnk`, JScript, DotNetToJScript, HTA, InstallUtil |

What happens after the first callback (payload formats, evasion, injection) is
covered in [Defense evasion](../defense-evasion/index.md).

## Detection themes from the OSEP notes

The OSEP notes open with a defensive review that lists what to look for. They
apply to every page in this section:

- Office applications launching scripting engines or command interpreters.
- Unexpected outbound connections from user workstations.
- Scripts downloaded and run without an expected file on disk.
- Unusual cross-process memory access, remote threads or APC activity.
- Unexpected changes to local Administrators group membership.
- Web server processes reading unusual files or starting command
  interpreters.

The same review gives a response checklist: preserve logs and evidence,
reconstruct process ancestry and network destinations, compare accounts and
binaries with a known baseline, restore lab snapshots where required, and
document findings and cleanup.

## Controls that stop most client-side attacks

| Control | Stops |
|---|---|
| Office default block on macros from the internet | Macro documents delivered by mail or download |
| Attack surface reduction rules (Office, script, e-mail) | Child processes, Win32 API calls and injection from Office; script droppers |
| App Control or AppLocker with Microsoft's recommended block rules | `mshta.exe`, `InstallUtil.exe`, script hosts for standard users |
| Script and HTA file associations set to Notepad | Double-click execution of `.js`, `.vbs`, `.hta` |
| Mail gateway attachment policy | `.hta`, `.js`, `.lnk`, `.library-ms`, macro-enabled files from outside |
| Egress filtering and web proxy | Download cradles and callbacks to unknown hosts |
| PowerShell script-block logging and AMSI | Hidden or encoded PowerShell stages |
