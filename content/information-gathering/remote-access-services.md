---
title: Remote access services
description: Enumerate FTP, SSH, Telnet, TFTP, RDP, VNC and WinRM — banners, anonymous access, supported authentication and encryption — and what each finding means.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §4
related:
  - information-gathering/network-scanning
  - credentials/password-attacks
  - linux-security/ssh-security
  - windows-security/remote-access
  - post-exploitation/file-transfer
references:
  - attack-t1021
  - attack-t1021-001
  - attack-t1021-004
  - attack-t1021-006
  - rfc-4253
  - rfc-1350
  - rfc-6143
  - openssh-ssh
  - openssh-sshd-config
  - ms-winrm
  - ms-rdp-nla
  - nmap-nsedoc
---

## Overview

Remote access services let administrators log in or move files: FTP (21),
SSH (22), Telnet (23), TFTP (69/UDP), RDP (3389), VNC (5900 and up) and WinRM
(5985 HTTP, 5986 HTTPS). Enumeration answers three questions for each one:
what software and version is listening, which authentication methods it
accepts (including none), and whether traffic is encrypted.

## Purpose

- Identify versions to check against advisories.
- Find access that needs no credentials: anonymous FTP, TFTP, VNC without a
  password.
- Record cleartext protocols (FTP, Telnet, TFTP, VNC without TLS) and weak
  encryption as findings.
- Know which services will accept credentials found later, without guessing
  passwords against them.

## Technical explanation

### FTP (21/TCP)

FTP sends user names, passwords and files in clear text. Servers may allow
anonymous login (user `anonymous`, any password). A writable anonymous
directory that is also served by a web server lets anyone publish files to
the site. FTP has two data-connection modes: active (the server connects back
to the client) and passive (the client opens the data connection), and
firewalls often allow only one of them.

### SSH (22/TCP)

The SSH banner names the implementation and version. The server advertises
its host keys, key-exchange, cipher and MAC algorithms, and the user
authentication methods it accepts (`publickey`, `password`,
`keyboard-interactive`). Old algorithms such as `diffie-hellman-group1-sha1`,
CBC ciphers or `ssh-rsa` with SHA-1 are findings. Private keys found during
an assessment must have mode `600` before OpenSSH will use them; keys in
PuTTY's `.ppk` format need converting first. See
[SSH security](../linux-security/ssh-security.md) for keys, agents and
hardening.

Accounts limited to file transfer are often enforced by a wrapper: a forced
command or login shell that inspects `SSH_ORIGINAL_COMMAND` and runs only
`scp` or `sftp`. The wrapper is part of the security boundary. If the account
can overwrite the wrapper (for example by uploading over it with `scp`), it
decides what runs at the next login. The wrapper must be owned by root and
read-only to the account. The source notes describe replacing such a wrapper
with one that starts a reverse shell; that is not reproduced here.

### Telnet (23/TCP)

Telnet is an unencrypted remote terminal. Its presence is a finding on its
own. Network devices often still expose it.

### TFTP (69/UDP)

TFTP has no authentication and no directory listing: a client must know the
file name to download it, and uploads are allowed if the server is
configured to accept them. Servers often hold network device configurations
and boot images, so guessing common file names can reveal configurations with
credentials.

### RDP (3389/TCP)

Remote Desktop supports Network Level Authentication (NLA), which
authenticates the user before a session is created. Without NLA, the login
screen is exposed to anyone who connects. The `rdp-ntlm-info` script reads
the NetBIOS and DNS names and OS build from the NTLM challenge without
credentials.

### VNC (5900/TCP and up)

VNC (RFB protocol) supports no authentication, a single shared password
(VNC authentication, limited to eight characters) or vendor-specific schemes.
Display `:N` listens on port `5900+N`. Traffic is unencrypted unless tunnelled
or the vendor adds TLS.

### WinRM (5985/5986 TCP)

Windows Remote Management is the transport for PowerShell remoting. Port 5985
is HTTP (message-level encryption with Kerberos or NTLM), 5986 is HTTPS. Only
members of the local Administrators or Remote Management Users groups can use
it by default, so valid credentials alone are not enough. From Windows,
`Test-WSMan` checks that a listener answers without authenticating.

## Relevant tools

| Tool | Use |
|---|---|
| [Nmap](tool:nmap) | Banners and the NSE scripts listed below |
| [OpenSSH](tool:openssh) | SSH client: test which methods and algorithms a server accepts |
| [FTP, TFTP and Telnet clients](tool:ftp-tftp-and-telnet-clients) | Manual checks of anonymous access and banners |
| [FreeRDP](tool:xfreerdp) | RDP client |
| [TigerVNC viewer](tool:tigervnc-viewer) | VNC client |
| [PuTTYgen](tool:puttygen) | Convert PuTTY keys to OpenSSH format |
| [Enter-PSSession](tool:enter-pssession) | PowerShell remoting from Windows |
| [Evil-WinRM](tool:evil-winrm) | WinRM client used in labs (described, not shown) |

## Safe technical references

### FTP

Version, anonymous login and server type with NSE:

```bash
nmap -sV -p 21 --script ftp-anon,ftp-syst <target>
```

Log in manually (`anonymous` as the user name). `-p` uses passive mode, `-A`
forces active mode:

```bash
ftp -p <target>
```

Mirror an anonymous or authorized FTP share for offline review:

```bash
wget -r -np "ftp://anonymous:anonymous@<target>/"
```

### SSH

Host keys, authentication methods and algorithms:

```bash
nmap -p 22 --script ssh-hostkey,ssh-auth-methods,ssh2-enum-algos <target>
```

Check whether the server accepts password authentication for an account,
without trying a password (the server lists the methods it will accept):

```bash
ssh -o PreferredAuthentications=none -o PubkeyAuthentication=no <user>@<target>
```

Use a key you are authorized to use, and convert a PuTTY key first:

```bash
chmod 600 <key>
ssh -i <key> <user>@<target>
puttygen <key>.ppk -O private-openssh -o <key>
```

Copy files over SSH with an account you are authorized to use (`-P` is the
port for `scp`, unlike `ssh -p`; `-r` copies directories):

```bash
scp -P <port> -i <key> <user>@<target>:<remote-file> ./
scp -r <local-dir> <user>@<target>:<remote-dir>/
```

Connect to an old server that only offers legacy algorithms (lab and legacy
systems only; record the server's algorithms as a finding):

```bash
ssh -o KexAlgorithms=+diffie-hellman-group1-sha1 -o HostKeyAlgorithms=+ssh-rsa <user>@<target>
```

### Telnet

```bash
nmap -p 23 --script telnet-encryption,telnet-ntlm-info <target>
telnet <target> 23
```

### TFTP

TFTP is UDP; scan and guess common file names with NSE, then fetch a known
file:

```bash
sudo nmap -sU -p 69 --script tftp-enum <target>
tftp <target> -c get <remote-file>
```

### RDP

Encryption and NLA support, and host identity from NTLM:

```bash
nmap -p 3389 --script rdp-enum-encryption,rdp-ntlm-info <target>
```

Connect with an account issued for the assessment:

```bash
xfreerdp /v:<target> /u:<user> /d:<domain> /dynamic-resolution +clipboard
```

`/drive:<name>,<local-dir>` shares a local folder into the session, which is
also how files cross the connection. Use it only where the rules of engagement
allow file transfer; the server can block it with the *Do not allow drive
redirection* policy. `/size:1920x1080` sets a fixed resolution and
`+auto-reconnect` reconnects after a network drop. The notes also use
`rdesktop -u <user> -g 1920x1080 <target>`, an older client with the same
purpose; check that it supports NLA on your version before using it against
servers that require it.

### VNC

```bash
nmap -p 5900-5910 --script vnc-info,vnc-title <target>
vncviewer <target>::5900
```

### WinRM

Check the listener from Windows, then connect with authorized credentials:

```powershell
Test-WSMan -ComputerName <target>
Enter-PSSession -ComputerName <target> -Credential <domain>\<user>
```

From Linux, confirm the service with a version scan:

```bash
nmap -sV -p 5985,5986 <target>
```

## Important parameters

| Parameter | Meaning |
|---|---|
| `ftp -p` / `-A` | Passive / active data connections |
| `wget -r -np` | Recursive download without ascending to the parent directory |
| `PreferredAuthentications=none` | Ask the SSH server which methods it accepts without authenticating |
| `KexAlgorithms=+...`, `HostKeyAlgorithms=+...` | Re-enable a legacy algorithm for one connection |
| `chmod 600` | OpenSSH refuses private keys readable by others |
| `scp -P <port>`, `-r`, `-i <key>` | SCP port (capital P), recursive copy, identity file |
| `ssh -c <cipher>` | Offer only this cipher; the connection fails if the server does not support it |
| `tftp -c get <file>` | Run one TFTP command and exit |
| `/v:`, `/u:`, `/d:` | FreeRDP server, user and domain |
| `/cert:ignore` | Skip certificate validation (lab only; record the untrusted certificate) |
| `<host>::<port>` | TigerVNC syntax for an explicit TCP port (`<host>:<display>` adds 5900) |

## Common mistakes

- Script names copied from old notes: the Nmap scripts are `ssh2-enum-algos`
  (not `ssh3-enum-algos`), `realvnc-auth-bypass` (there is no
  `vnc-auth-bypass`), and there is no `rdp-banner` or `winrm-info` script.
- Expecting `ssh -2` or `-1` to change anything: OpenSSH removed SSH
  protocol 1 in version 7.6, and `-2` is the only protocol left.
- Disabling host key checking (`StrictHostKeyChecking=no` with
  `UserKnownHostsFile=/dev/null`) outside a lab. It removes the protection
  against man-in-the-middle attacks.
- Uploading test files to FTP or TFTP without written permission to modify
  the target.
- Guessing passwords against RDP, SSH or VNC without checking the lockout
  policy. See [Password attacks](../credentials/password-attacks.md).

## Detection opportunities

| Service | What to watch |
|---|---|
| FTP | Anonymous logins and uploads in the server's transfer log (`xferlog`, IIS FTP logs) |
| SSH | `sshd` authentication failures and accepted keys in `auth.log` or the journal; connections offering only legacy algorithms |
| RDP | Windows events 4624/4625 with logon type 10 (or 3 with NLA), and the TerminalServices-RemoteConnectionManager log (1149) |
| VNC | Connection and authentication entries in the VNC server log |
| WinRM | Microsoft-Windows-WinRM/Operational and PowerShell remoting logs (4103/4104 when script block logging is on), 4624 logon type 3 |
| Telnet, TFTP | Any traffic at all on networks where they should not exist |

## Mitigation

- Replace FTP, Telnet and TFTP with SFTP/SCP and authenticated transfer
  mechanisms; where they must stay, restrict them by firewall and disable
  anonymous write.
- SSH: disable password authentication where keys are used, remove legacy
  algorithms, and restrict logins with `AllowUsers` or `AllowGroups`.
- RDP: require NLA, put RDP behind a gateway or VPN, and use Remote
  Credential Guard for administrative sessions.
- VNC: tunnel over SSH or use a vendor build with TLS and per-user
  authentication.
- WinRM: limit the Remote Management Users group, prefer HTTPS listeners, and
  restrict source addresses with the Windows Firewall.
- Apply account lockout and MFA to every internet-facing login.
