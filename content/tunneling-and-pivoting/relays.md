---
title: Port relays and proxychains
description: Relaying a port through a pivot host with socat and ncat, chaining tools through SOCKS proxies with proxychains-ng, what each relay can and cannot carry, the source notes' socat and gost lines checked, and how relays look on the host and the network.
class: lab-concept
status: unverified
origin: tunneling/tunneling-pivoting.md §3, §4
related:
  - tunneling-and-pivoting/index
  - tunneling-and-pivoting/ssh
  - tunneling-and-pivoting/chisel
  - tunneling-and-pivoting/windows
  - post-exploitation/shells
references:
  - socat-man
  - proxychains-ng
  - attack-t1090
  - attack-t1572
---

## Overview

A relay listens on one port of a pivot host and copies each connection to
another address. Unlike an SSH or chisel tunnel it needs no software on
your machine and no encryption, which makes it the simplest pivot when you
can already run commands on a host that both sides can reach. It is also
the least discreet: the listening port is visible on the pivot, and the
traffic passes unchanged.

The OSCP notes give one socat relay (9.1, with `-ddd` debug output). The
repository's earlier tunneling file adds proxychains usage and gost. The
socat and proxychains lines are kept and were tested; the gost line was
already marked as wrong (`-F forward` is not a valid forward node) and is
not reproduced, and socat's shell-handler use belongs to
[Shells](../post-exploitation/shells.md).

## Purpose

- Reach an internal service through a host that can reach it.
- Run tools that do not support proxies through a SOCKS tunnel.
- Recognise relays on hosts you defend.

## Technical explanation

### socat

`socat <address1> <address2>` copies data between two addresses. For a
relay, the first is a listener and the second the destination:
`TCP-LISTEN:<port>,fork,reuseaddr` accepts connections, `fork` handles each
in a child process so more than one connection works, and `reuseaddr`
allows a quick restart. Add `bind=<address>` to listen on one interface
only. `-d` (repeat for more detail, up to `-dddd`) prints diagnostics to
stderr; the notes' `-ddd` is debugging, not required.

### ncat

`ncat -l <port> --sh-exec "ncat <host> <port>"` starts a new `ncat` for
each incoming connection and connects it to the destination. `-k` keeps
listening after the first connection.

### proxychains-ng

`proxychains4` preloads a library that intercepts a program's TCP
`connect()` calls and sends them through the proxies listed in its
configuration (`/etc/proxychains4.conf`, `~/.proxychains/proxychains.conf`
or a file given with `-f`).

- `strict_chain` (the default) uses every proxy in order; `dynamic_chain`
  skips dead ones.
- `proxy_dns` resolves names through the proxy, which internal host names
  need.
- `-q` hides the per-connection lines.
- Only dynamically linked programs that use libc's `connect()` work.
  Statically linked Go binaries ignore it; give them the proxy directly.
- SOCKS carries TCP only: `nmap` needs `-sT -Pn`, and UDP services and ping
  do not work through it.

## Relevant tools

- [socat](tool:socat), [ncat](tool:ncat).
- [proxychains-ng](tool:proxychains-ng).
- [netsh portproxy](windows.md) for relays on Windows without extra
  binaries.

## Safe technical references

A relay on the pivot: port 8080 on the pivot's internal interface forwards
to port 80 of an internal host. Tested with socat 1.8.0:

```bash class=lab-concept
socat TCP-LISTEN:8080,bind=<ip>,fork,reuseaddr TCP:<internal-host>:80
```

The same with ncat, kept listening for more than one connection:

```bash class=lab-concept
ncat -lk <ip> 8080 --sh-exec "ncat <internal-host> 80"
```

A proxychains configuration file for a SOCKS proxy on your loopback
port 1080:

```text
strict_chain
proxy_dns
[ProxyList]
socks5 127.0.0.1 1080
```

Using it for single tools, quietly and with an explicit configuration
file:

```bash class=lab-concept
proxychains4 -q -f <file> nmap -sT -Pn -n -p 22,80,445,3389 <internal-host>
proxychains4 -q -f <file> curl -s http://<internal-host>/
```

Listening sockets and the processes that own them on a Linux host
(useful for spotting relays):

```bash class=defensive
sudo ss -tlnp
```

## Important parameters

| Tool | Option | Meaning |
|---|---|---|
| socat | `TCP-LISTEN:<port>` | Listen for TCP connections |
| socat | `fork`, `reuseaddr`, `bind=<ip>` | One child per connection; allow quick re-bind; listen on one address |
| socat | `TCP:<host>:<port>` | Connect to the destination |
| socat | `-d` to `-dddd` | Diagnostic output levels |
| ncat | `-l`, `-k`, `--sh-exec` | Listen; keep listening; run a command for each connection |
| proxychains4 | `-q`, `-f <file>` | Quiet; configuration file |
| proxychains4 | `strict_chain`, `dynamic_chain`, `proxy_dns` | Chain mode; resolve names through the proxy |

## Common mistakes

- Leaving out `fork`: the relay handles one connection and exits.
- Listening on every interface of a pivot that faces other networks.
- Expecting proxychains to work with statically linked tools, ICMP or UDP.
- Forgetting `proxy_dns` and then failing to resolve internal names.
- Leaving relays running after the test; record and stop each one. See
  [Evidence and clean-up](../post-exploitation/evidence-and-cleanup.md).

## Detection opportunities

- **Host:** new listening ports owned by `socat`, `ncat`, `nc` or a script
  interpreter (`ss -tlnp`, Sysmon event 3 on Windows, EDR network events);
  these binaries in unusual paths such as `/tmp` or `/dev/shm`.
- **Network:** a host that suddenly relays traffic between two segments,
  visible as connections in on one port matched by connections out to
  another host with the same timing and volume.
- **Process lineage:** relay tools started from a web server, database or
  other service account.

## Mitigation

- Segment networks so that a single compromised host cannot reach every
  internal service; filter outbound connections from servers.
- Application control on servers to stop unapproved binaries such as
  socat and ncat.
- Monitor for new listening ports on servers.
