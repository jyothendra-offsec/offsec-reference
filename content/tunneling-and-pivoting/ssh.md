---
title: SSH tunnels and sshuttle
description: Local, remote and dynamic SSH port forwards, reverse SOCKS from a host that can only connect out, jump hosts, the Windows OpenSSH client, and sshuttle — what each form does, which side listens, the notes' mislabelled "dynamic" forward, and how forwarding shows up in logs.
class: lab-concept
status: unverified
origin: tunneling/tunneling-pivoting.md §1, §8
related:
  - tunneling-and-pivoting/index
  - tunneling-and-pivoting/relays
  - tunneling-and-pivoting/windows
  - tunneling-and-pivoting/chisel
  - linux-security/ssh-security
references:
  - openssh-ssh
  - openssh-ssh-config
  - openssh-sshd-config
  - sshuttle-docs
  - proxychains-ng
  - ms-openssh-windows
  - attack-t1572
  - attack-t1090
---

## Overview

An SSH connection can carry other TCP connections. Which end listens and
which end connects onward is the only difference between the forms:

| Form | Option | Listens on | Connects onward from | Typical use |
|---|---|---|---|---|
| Local forward | `-L [bind:]port:host:hostport` | Your machine | The SSH server | Reach one internal service through a pivot |
| Dynamic forward | `-D [bind:]port` | Your machine (SOCKS) | The SSH server | Reach many internal hosts through a pivot |
| Remote forward | `-R [bind:]port:host:hostport` | The SSH server | Your machine | Expose a service on your side to the server's side |
| Remote dynamic | `-R [bind:]port` | The SSH server (SOCKS) | Your machine | A host that can only connect out gives you a SOCKS proxy into its network |

All four were tested with OpenSSH 9.6 against a test server: each carried
an HTTP request end to end. Remote dynamic forwarding needs OpenSSH 7.6 or
later on the client.

The OSCP notes cover this in 9.2 to 9.6 and OSEP in 6.3 (sshuttle). One
correction: 9.6 calls `ssh -N -R <port>:localhost:<port> ...` "dynamic port
forwarding" and then configures it as a SOCKS proxy. A forward with a
destination is a fixed forward; for a SOCKS proxy on the server side give
only the port (`-R <port>`).

## Purpose

- Reach services on a network you can only enter through one host with SSH.
- Give a host that cannot accept connections a way to expose its network
  to you, by connecting out.
- Recognise SSH forwarding in server configuration and logs.

## Technical explanation

### Binding and GatewayPorts

By default `-L` and `-D` listen on 127.0.0.1 only. The notes bind them to
`0.0.0.0`, which lets any host that can reach your machine use the tunnel —
other students on a lab network, or anyone on a client's network. Bind to
127.0.0.1 unless others must use it.

For `-R`, the SSH server decides: with `GatewayPorts no` (the default) the
listener is on the server's loopback whatever bind address you ask for;
`GatewayPorts clientspecified` honours it.

### Useful options

- `-N`: do not run a remote command; the connection only carries forwards.
- `-f`: go to the background after authentication.
- `-o ExitOnForwardFailure=yes`: fail instead of connecting without the
  forward when the port is taken.
- `-o ServerAliveInterval=60`: send keepalives so idle tunnels survive NAT
  timeouts.
- `-J user@host[:port]`: connect through one or more jump hosts
  (`ProxyJump`), with the end-to-end session encrypted to the final host.

### SOCKS and proxychains

A dynamic forward is a SOCKS 4/5 proxy. Programs that support SOCKS use it
directly (`curl --socks5-hostname`, browsers); others can be wrapped with
[proxychains-ng](tool:proxychains-ng), which intercepts their TCP
connections. SOCKS carries TCP only: no ICMP, no raw packets, so `nmap` must
use `-sT -Pn` through it.

### sshuttle

sshuttle runs a small Python helper on the SSH server and redirects
traffic to chosen subnets on your machine into the tunnel with firewall
rules, so programs need no proxy settings. It needs root (or sudo) on your
machine and Python on the server, but no root there. It carries TCP, and
DNS with `--dns`; not UDP in general or ICMP.

### Windows OpenSSH client

Windows 10 1809 and later include `ssh.exe` in
`C:\Windows\System32\OpenSSH`. It supports the same `-L`, `-R`, `-D` and
`-N` options, so a Windows host can open a remote dynamic forward back to
an SSH server you control (notes 9.6).

## Relevant tools

- [OpenSSH](tool:openssh) client and server.
- [sshuttle](tool:sshuttle).
- [proxychains-ng](tool:proxychains-ng).
- [Plink](tool:plink) where only PuTTY tools are available; see
  [Windows pivoting](windows.md).

## Safe technical references

Local forward: port 8080 on your loopback reaches port 80 of an internal
host, through the pivot:

```bash class=lab-concept
ssh -N -L 127.0.0.1:8080:<internal-host>:80 <user>@<jump-host>
```

Dynamic forward: a SOCKS proxy on your loopback port 1080:

```bash class=lab-concept
ssh -N -D 127.0.0.1:1080 <user>@<jump-host>
```

Remote dynamic forward, run *on the pivot*: it connects out to your SSH
server and opens a SOCKS proxy there on port 1080 that reaches the pivot's
networks:

```bash class=lab-concept
ssh -N -R 1080 <user>@<host>
```

A fixed remote forward: port 8443 on the SSH server's loopback reaches
port 443 of a host on the client's side:

```bash class=lab-concept
ssh -N -R 127.0.0.1:8443:<internal-host>:443 <user>@<host>
```

Through a jump host, with a local forward on the final hop:

```bash class=lab-concept
ssh -N -L 127.0.0.1:8080:<internal-host>:80 -J <user>@<jump-host> <user>@<host>
```

A proxychains configuration for the SOCKS proxy (in
`/etc/proxychains4.conf`, or a file given with `-f`), and a connect scan
through it:

```text
[ProxyList]
socks5 127.0.0.1 1080
```

```bash class=lab-concept
proxychains4 -q nmap -sT -Pn -n -p 22,80,445 <internal-host>
```

sshuttle, routing one internal network through the pivot with a key file:

```bash class=lab-concept
sshuttle -r <user>@<jump-host> --ssh-cmd "ssh -i <file>" <internal-cidr>
```

On the SSH server, which forwarding the configuration allows (needs root
to read the full effective configuration):

```bash class=defensive
sudo sshd -T | grep -Ei 'allowtcpforwarding|gatewayports|permitopen|permitlisten|allowstreamlocalforwarding'
```

## Important parameters

| Option | Meaning |
|---|---|
| `-L [bind:]port:host:hostport` | Local forward |
| `-R [bind:]port:host:hostport` | Remote forward |
| `-D [bind:]port` | Local SOCKS proxy |
| `-R [bind:]port` | Remote SOCKS proxy (OpenSSH 7.6+) |
| `-N`, `-f` | No remote command; background after login |
| `-J` | Jump host(s) |
| `sshuttle -r`, `--dns`, `-x`, `-N` | Remote, forward DNS, exclude a range, discover subnets automatically |

## Common mistakes

- Binding forwards to `0.0.0.0`, which opens the tunnel to everyone who
  can reach your machine.
- Expecting `-R 0.0.0.0:...` to listen on all interfaces when the server
  has `GatewayPorts no`.
- Calling a fixed `-R` forward "dynamic" and pointing proxychains at it.
- Running `nmap` through SOCKS without `-sT -Pn`: SYN scans and ping
  probes do not pass through a proxy.
- Running sshuttle through proxychains (as OSEP 6.3 does): sshuttle
  already tunnels over SSH, and wrapping it adds a second hop that is
  rarely needed.

## Detection opportunities

- **sshd logs:** with `LogLevel VERBOSE` or higher, sshd records forwarding
  requests; long-lived sessions with no TTY (`-N`) and large transfer
  volumes stand out.
- **Network:** an SSH session from a server to an outside address that is
  not a known administration host; listening sockets owned by `sshd` on
  unexpected ports (`-R`) or by `ssh` on a workstation (`-L`, `-D`).
- **Windows:** `ssh.exe` started by a service account or from a web
  server's process tree (Sysmon event 1), and outbound TCP 22 from servers.
- **Configuration:** `AllowTcpForwarding`, `GatewayPorts` and
  `PermitListen` changes on servers.

## Mitigation

- Set `AllowTcpForwarding no` (or `local` only) and `GatewayPorts no` on
  servers that do not need forwarding; use `PermitOpen` and `PermitListen`
  to restrict what may be forwarded.
- Restrict outbound SSH from servers to known destinations at the firewall.
- Use separate keys for automation with `restrict` and `permitopen=` in
  `authorized_keys`.
