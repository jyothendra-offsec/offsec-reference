---
title: Pivoting through Windows hosts
description: Port forwarding from Windows hosts with built-in netsh portproxy, the Windows OpenSSH client and PuTTY's Plink — what each needs, how to pin the server's host key instead of piping "y", how to list and remove rules, and the registry keys, services and logs that reveal them.
class: lab-concept
status: unverified
origin: tunneling/tunneling-pivoting.md §6
related:
  - tunneling-and-pivoting/index
  - tunneling-and-pivoting/ssh
  - tunneling-and-pivoting/relays
  - windows-security/remote-access
references:
  - ms-netsh-portproxy
  - putty-plink
  - ms-openssh-windows
  - attack-t1090
  - attack-t1572
---

## Overview

Windows hosts can forward ports without third-party tools: `netsh
interface portproxy` creates persistent TCP relays, and Windows 10 1809 and
later ship an OpenSSH client. Where neither fits, PuTTY's command-line
client Plink offers the same forwarding options as OpenSSH.

The OSCP notes cover Windows SSH (9.6), Plink (9.7) and netsh (9.8). The
Plink section downloads `nc.exe` and starts a reverse shell before setting
up the tunnel; the shell part is covered as a concept in
[Shells](../post-exploitation/shells.md). Two other points are corrected
here:

- The notes accept Plink's host-key prompt by piping `echo y` into it. That
  accepts *any* key, including an interceptor's. Plink's `-hostkey` option
  pins the expected fingerprint and `-batch` makes it fail instead of
  prompting.
- `-pw <password>` puts the password on the command line, where process
  auditing (event 4688 with command lines, Sysmon event 1) records it. Use a
  key with `-i` where possible.

## Purpose

- Reach internal services from a Windows pivot.
- List and remove forwarding rules after a test.
- Find forwarding set up by someone else.

## Technical explanation

### netsh portproxy

`netsh interface portproxy add v4tov4 listenaddress=<a> listenport=<p>
connectaddress=<b> connectport=<q>` makes Windows listen on `<a>:<p>` and
relay each TCP connection to `<b>:<q>`. Rules:

- need an elevated prompt to add or delete;
- are stored in the registry under
  `HKLM\SYSTEM\CurrentControlSet\Services\PortProxy\v4tov4\tcp` and
  survive reboots;
- are served by the IP Helper service (`iphlpsvc`), which owns the
  listening socket;
- need an inbound firewall rule for the listening port if the firewall is
  on (notes 9.8 add one with `netsh advfirewall firewall add rule`, which
  should be removed afterwards too).

`v4tov6`, `v6tov4` and `v6tov6` exist for mixed address families. Only TCP
is relayed.

### Windows OpenSSH client

`ssh.exe` in `C:\Windows\System32\OpenSSH` accepts the same `-L`, `-R`,
`-D` and `-N` options as on Linux. A remote dynamic forward (`-R <port>`)
from the Windows host to your SSH server gives you a SOCKS proxy into the
host's networks; see [SSH tunnels](ssh.md).

### Plink

Plink 0.81 was tested against an OpenSSH 9.6 server: `-R` carried an HTTP
request end to end with the host key pinned. Its options mirror OpenSSH:
`-L`, `-R` and `-D` for forwards, `-N` for no shell, `-P` for the port and
`-l` for the user.

## Relevant tools

- `netsh` (built in).
- [OpenSSH](tool:openssh) client for Windows.
- [Plink](tool:plink).

## Safe technical references

List existing port proxy rules:

```cmd class=assessment
netsh interface portproxy show all
```

The same from the registry, which also catches rules written directly:

```powershell class=defensive
Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Services\PortProxy\v4tov4\tcp' -ErrorAction SilentlyContinue
```

Add a rule on the pivot (elevated): port 8080 on the pivot's address
relays to RDP on an internal host:

```cmd class=lab-concept
netsh interface portproxy add v4tov4 listenaddress=<ip> listenport=8080 connectaddress=<internal-host> connectport=3389
```

Confirm the listener, then remove the rule when finished:

```cmd class=lab-concept
netstat -ano | findstr :8080
netsh interface portproxy delete v4tov4 listenaddress=<ip> listenport=8080
```

Plink: a remote forward from the Windows host to your SSH server, with the
server's host key pinned and no prompts. Get the fingerprint on the server
with `ssh-keygen -lf <file>` against its public host key:

```cmd class=lab-concept
plink.exe -ssh -batch -hostkey "<fingerprint>" -i <file> -N -R 127.0.0.1:8443:<internal-host>:443 <user>@<host>
```

Where the OpenSSH client is installed, its version and location:

```cmd class=assessment
where ssh
ssh -V
```

## Important parameters

| Tool | Option | Meaning |
|---|---|---|
| netsh | `listenaddress`, `listenport` | Where the pivot listens |
| netsh | `connectaddress`, `connectport` | Where it relays to |
| netsh | `show all`, `delete v4tov4`, `reset` | List, remove one, remove all rules |
| plink | `-batch` | Fail instead of prompting |
| plink | `-hostkey <fingerprint>` | Accept only this server key |
| plink | `-i <key>` | Private key (PuTTY `.ppk` format) |
| plink | `-L`, `-R`, `-D`, `-N`, `-P`, `-l` | As in OpenSSH |

## Common mistakes

- Piping `y` into Plink to accept an unknown host key.
- Passwords on the command line with `-pw`.
- Forgetting that portproxy rules persist across reboots, and the firewall
  rule that was added with them.
- Expecting portproxy to relay UDP.
- Using a key in OpenSSH format with Plink; convert it with PuTTYgen
  first.

## Detection opportunities

- **Registry:** values under `...\Services\PortProxy\v4tov4\tcp`
  (Sysmon event 13). Legitimate use is rare on most hosts.
- **Network:** `svchost.exe` hosting `iphlpsvc` listening on new ports;
  connections relayed from that port to internal hosts.
- **Process creation:** `netsh.exe interface portproxy add`,
  `netsh advfirewall firewall add rule`, `plink.exe` and `ssh.exe` with
  `-R`/`-L`/`-D` arguments, especially from service accounts (event 4688,
  Sysmon event 1).
- **Firewall:** new inbound rules (event 4946 with "Audit MPSSVC
  Rule-Level Policy Change").

## Mitigation

- Alert on the PortProxy registry key and on netsh portproxy commands.
- Restrict who is a local administrator; portproxy needs elevation.
- Filter outbound SSH from workstations and servers.
- Application control for `plink.exe` and other unapproved tools.
