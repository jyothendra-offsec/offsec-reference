---
title: Remote access to Windows hosts
description: Connecting to Windows hosts with credentials you were given — RDP with xfreerdp and rdesktop, PowerShell remoting and WinRM, and OpenSSH — the read-only checks that show whether each is enabled and who may use it, the source notes' errors on NLA and the FreeRDP hash option, and the logon events each method leaves.
class: sensitive
status: unverified
origin: privilege-escalation/windows-privesc.md
related:
  - windows-security/index
  - windows-security/enumeration
  - windows-security/user-account-control
  - defense-evasion/security-control-bypass
  - credentials/ntlm
  - active-directory/lateral-movement
references:
  - freerdp
  - rdesktop
  - ms-rdp-nla
  - ms-win32-tsgeneralsetting
  - ms-get-netfirewallrule
  - ms-get-localgroupmember
  - ms-winrm
  - ms-enter-pssession
  - ms-test-wsman
  - ms-openssh-windows
  - ms-event-4624
  - attack-t1021-001
  - attack-t1021-006
---

## Overview

Windows offers three common ways in for someone who holds valid
credentials: Remote Desktop (RDP, TCP 3389), Windows Remote Management
(WinRM, TCP 5985 for HTTP and 5986 for HTTPS) for PowerShell remoting, and,
on newer systems, OpenSSH Server (TCP 22). Which one works depends on
whether the service is enabled, whether the firewall allows it, and whether
the account is in the group that grants access.

The OSCP notes (18.4) give `xfreerdp` and `rdesktop` connection lines and
a sequence for turning RDP on: disabling Network Level Authentication,
setting `fDenyTSConnections`, adding users to Remote Desktop Users, opening
the firewall and creating a new domain administrator. Connecting with
credentials you were given is ordinary administration and is kept here.
Changing a host's remote-access configuration or creating accounts is a
persistence technique ([T1098](https://attack.mitre.org/techniques/T1098/)
and related); those steps are described, not reproduced, and belong only
in an agreed scope with a clean-up record.

Corrections to the notes:

- `UserAuthenticationRequired = 1` means **NLA is required**, not that RDP
  is disabled. RDP is disabled when `fDenyTSConnections` is 1.
- FreeRDP has no `/H:` option; the hash option is `/pth:`, which works only
  when the server has Restricted Admin mode enabled. Restricted Admin and
  pass-the-hash are covered in
  [Security control bypass](../defense-evasion/security-control-bypass.md#rdp-restricted-admin-and-pass-the-hash).
- Step 3 of the notes' "new user" sequence adds the account to
  "Remote Management Users" (WinRM), not "Remote Desktop Users", although
  the comment says RDP.

## Purpose

- Decide which remote access method a host offers, from the inside or from
  the network.
- Connect with legitimately held credentials.
- Recognise each method in authentication logs.

## Technical explanation

### Remote Desktop

The RDP listener is controlled by `fDenyTSConnections` under
`HKLM\System\CurrentControlSet\Control\Terminal Server` (0 allows
connections). Network Level Authentication (NLA) makes the client
authenticate with CredSSP before a session and logon screen are created,
which reduces exposure of the logon UI. Access is granted to members of the
local Administrators and Remote Desktop Users groups through the "Allow log
on through Remote Desktop Services" user right. A successful RDP logon is
Security event 4624 with logon type 10 (RemoteInteractive), or type 7 when
reconnecting to an existing session, and event 1149 in
`Microsoft-Windows-TerminalServices-RemoteConnectionManager/Operational`.

### WinRM and PowerShell remoting

`Enable-PSRemoting` (default on Windows Server since 2012) starts WinRM,
creates an HTTP listener on 5985 and firewall rules. Members of
Administrators and Remote Management Users may connect. Traffic over HTTP
is still encrypted at the message level when Kerberos or NTLM is used. A
remoting logon is event 4624 type 3 (Network), and the session appears in
`Microsoft-Windows-WinRM/Operational` and, with script block logging, in
event 4104. Tools such as Evil-WinRM use the same protocol from Linux.

### OpenSSH Server

Windows 10 1809, Server 2019 and later include OpenSSH Server as an
optional feature. When installed, `sshd` runs as a service; administrators'
public keys are read from `C:\ProgramData\ssh\administrators_authorized_keys`
rather than from the user profile.

## Relevant tools

- [xfreerdp](tool:xfreerdp) and [rdesktop](tool:rdesktop) as RDP clients.
- [Enter-PSSession](tool:enter-pssession) for PowerShell remoting, and
  [Evil-WinRM](tool:evil-winrm) as a Linux WinRM shell.
- [OpenSSH](tool:openssh) clients.
- [Nmap](tool:nmap) for checking which ports answer.

## Safe technical references

Whether RDP is enabled (0 = enabled) and whether NLA is required (1 =
required):

```powershell class=assessment
Get-ItemProperty -Path 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name fDenyTSConnections
Get-CimInstance -Namespace root\cimv2\TerminalServices -ClassName Win32_TSGeneralSetting -Filter "TerminalName='RDP-tcp'" | Select-Object TerminalName, UserAuthenticationRequired
```

Firewall rules for Remote Desktop and WinRM:

```powershell class=assessment
Get-NetFirewallRule -DisplayGroup 'Remote Desktop' | Select-Object DisplayName, Enabled, Direction, Profile
Get-NetFirewallRule -DisplayGroup 'Windows Remote Management' | Select-Object DisplayName, Enabled, Direction, Profile
```

Who may connect:

```powershell class=assessment
Get-LocalGroupMember -Group 'Remote Desktop Users'
Get-LocalGroupMember -Group 'Remote Management Users'
```

Whether WinRM answers on a host, from another Windows machine:

```powershell class=assessment
Test-WSMan -ComputerName <host>
```

Whether the OpenSSH server feature is installed (elevated prompt):

```powershell class=assessment
Get-WindowsCapability -Online -Name OpenSSH.Server*
```

From Linux, which of the three ports answer:

```bash class=assessment
nmap -Pn -p 22,3389,5985,5986 <target>
```

Connect over RDP with a domain account, a clipboard and a shared folder.
`/u:` also accepts `DOMAIN\user` and `user@domain`; leave out `/p:` to be
prompted, which keeps the password out of the shell history:

```bash class=administration
xfreerdp /v:<host> /u:<user> /d:<domain> /size:1920x1080 +clipboard /drive:share,<dir>
```

The same with rdesktop, prompting for the password (`-p -`) and using 80%
of the screen:

```bash class=administration
rdesktop -u <user> -d <domain> -p - -g 80% <host>
```

A PowerShell remoting session:

```powershell class=administration
Enter-PSSession -ComputerName <host> -Credential <domain>\<user>
```

## Important parameters

| Option | Meaning |
|---|---|
| `xfreerdp /v:<server>[:port]` | Server to connect to |
| `xfreerdp /u:` `/d:` `/p:` | User, domain, password (omit `/p:` to be prompted) |
| `xfreerdp /size:<w>x<h>` or `/size:<n>%` | Window size; `/dynamic-resolution` follows window resizes |
| `xfreerdp +clipboard` | Share the clipboard |
| `xfreerdp /drive:<name>,<path>` | Share a local directory with the session as `\\tsclient\<name>` |
| `xfreerdp /cert:ignore` | Accept any server certificate. Only in labs: it removes protection against interception |
| `rdesktop -g WxH` or `-g N%` | Geometry |
| `rdesktop -p -` | Prompt for the password |
| `rdesktop -r disk:<name>=<path>` | Share a local directory |

## Common mistakes

- Reading `UserAuthenticationRequired` as the RDP on/off switch.
- Passing the password with `/p:` on shared systems: it is visible in the
  process list and shell history.
- Using `/cert:ignore` outside a lab, which accepts a man-in-the-middle's
  certificate silently.
- Expecting a local (non-RID-500) administrator to administer a host over
  WinRM: remote UAC filters its token unless `LocalAccountTokenFilterPolicy`
  is 1. See [User Account Control](user-account-control.md#remote-uac).
- Turning on RDP, disabling NLA or adding accounts on a client's host
  without written approval, and without recording the change for reversal.

## Detection opportunities

- **RDP:** event 4624 logon type 10 (or 7 on reconnect), event 1149 in
  TerminalServices-RemoteConnectionManager, and 4778/4779 for session
  reconnect and disconnect. Sources that do not normally administer the host
  stand out.
- **WinRM:** event 4624 type 3 with `WinRM`-related process
  `wsmprovhost.exe` starting on the target; WinRM Operational log entries;
  PowerShell event 4104 for the commands run.
- **SSH:** the OpenSSH/Operational log records accepted and failed
  authentications.
- **Configuration changes** from the notes' "enable" sequence:
  registry writes to `fDenyTSConnections`, NLA set to 0 through
  `SetUserAuthenticationRequired`, firewall rule changes (event 4946/4947
  with "Audit MPSSVC Rule-Level Policy Change"), group membership changes
  (4732 for local groups, 4728/4756 for domain groups) and account creation
  (4720).

## Mitigation

- Allow RDP and WinRM only from administration hosts, by firewall rule or
  network segmentation.
- Require NLA, and keep Remote Desktop Users and Remote Management Users
  membership minimal and reviewed.
- Use Remote Credential Guard or Restricted Admin deliberately, knowing
  that Restricted Admin enables hash-based RDP logons.
- Alert on changes to remote-access settings and privileged group
  membership.
