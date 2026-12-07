---
title: chisel
description: How chisel carries TCP and UDP tunnels inside an SSH session over HTTP or WebSocket, forward and reverse port forwards, forward and reverse SOCKS, which side listens on which port, fingerprint pinning and authentication, all checked against the chisel README, and how the traffic shows up to defenders.
class: lab-concept
status: unverified
origin: tunneling/tunneling-pivoting.md §2
related:
  - tunneling-and-pivoting/index
  - tunneling-and-pivoting/ligolo-ng
  - tunneling-and-pivoting/ssh
  - tunneling-and-pivoting/relays
references:
  - chisel
  - proxychains-ng
  - attack-t1572
  - attack-t1090
---

## Overview

chisel is a single Go program that runs as either a **server** or a
**client**. The client connects to the server over HTTP and upgrades to a
WebSocket; inside that connection the two run an SSH session, so the
tunnel is always encrypted even over plain `http://`. Through it the client
asks for one or more **remotes**: port forwards or a SOCKS5 proxy, in either
direction.

This page was checked against the `chisel server --help` and
`chisel client --help` text in the project README on its master branch.
The binaries were not run for this page.

The OSCP notes (10.2) and the earlier version of this page describe four
setups. They are correct in substance. Points worth adding:

- The server listens on port 8080 when `-p` (`--port`) is not given, and on
  all interfaces (`--host` falls back to `0.0.0.0`).
- In a reverse remote such as `R:<port>:socks`, the port opens on the
  **server**, not on the remote machine. The notes' placeholder name
  `<REMOTE_PORT>` for it in 10.2.4 is misleading; it is a port on your own
  machine if you run the server there.
- The tip to "add `--auth user:pass`" needs the server side as well:
  `--auth` on the server defines the accepted user, `--auth` on the client
  supplies it. The README states that an auth string without a colon is a
  fatal start-up error.
- The client should pin the server's key with `--fingerprint`; the README
  calls it "strongly recommended".

## Purpose

- Forward ports or run a SOCKS proxy through a host that can reach the web
  but not much else, since the transport is ordinary HTTP or WebSocket.
- Give a host that can only connect outwards a way to expose its network to
  you (reverse mode).
- Recognise chisel traffic and binaries.

## Technical explanation

### Remotes

Each remote has the form
`<local-host>:<local-port>:<remote-host>:<remote-port>/<protocol>`. Per the
help text, `local-host` defaults to `0.0.0.0`, `local-port` to
`remote-port`, `remote-host` to `127.0.0.1` and the protocol to `tcp`.

- **Forward remote** (`<local-port>:<target>:<port>`): the **client**
  listens on `local-port`, and connections leave from the **server** towards
  the target.
- **Reverse remote** (`R:<server-port>:<target>:<port>`): the **server**
  listens, and connections leave from the **client**. The server must be
  started with `--reverse`.
- **`socks`** in place of host and port ends the connection at the server's
  SOCKS5 proxy (server started with `--socks5`). It listens on
  `127.0.0.1:1080` unless you give a port, as in `5000:socks`.
- **`R:socks`** listens on the server's port 1080 and ends at the client's
  SOCKS5 proxy, so traffic leaves from the client's network.
- `socks` supports TCP CONNECT only; `udpsocks` adds UDP ASSOCIATE.

### Which way round

| Goal | Server runs on | Client runs on | Remote |
|---|---|---|---|
| Reach one internal port, pivot can accept inbound | pivot | your machine | `<local-port>:<target>:<port>` |
| Reach one internal port, pivot can only connect out | your machine (`--reverse`) | pivot | `R:<local-port>:<target>:<port>` |
| SOCKS into the internal network, pivot can accept inbound | pivot (`--socks5`) | your machine | `<local-port>:socks` |
| SOCKS into the internal network, pivot can only connect out | your machine (`--reverse`) | pivot | `R:socks` |

The last row is the one most often used, because outbound HTTP from an
internal host is more often allowed than inbound connections to it.

### Security of the tunnel

The README states that encryption is always on. The server creates an ECDSA
key pair at each start (or loads one with `--keyfile`) and prints its
fingerprint; the client also prints the fingerprint it sees. Without
`--fingerprint` on the client, anyone who can intercept the connection can
impersonate the server. `--authfile` on the server takes a JSON file of
users and the remotes each may use; SOCKS access then needs an entry that
matches `socks`.

## Relevant tools

- [chisel](tool:chisel).
- [proxychains-ng](tool:proxychains-ng), to send tools that do not speak
  SOCKS through a chisel SOCKS listener.
- [Ligolo-ng](tool:ligolo-ng), which routes whole networks instead of
  offering SOCKS and forwards.

## Safe technical references

All four setups use the options shown in the README's help text.

Forward remote: the server runs on the pivot, and your client listens on
`<local-port>` and reaches `<target>:<port>` from the pivot:

```bash class=lab-concept
chisel server -p <port>
```

```bash class=lab-concept
chisel client --fingerprint <fingerprint> <pivot>:<port> <local-port>:<target>:<target-port>
```

Reverse remote: the server runs on your machine and listens on
`<local-port>`, connections leave from the pivot:

```bash class=lab-concept
chisel server -p <port> --reverse
```

```bash class=lab-concept
chisel client --fingerprint <fingerprint> <host>:<port> R:<local-port>:<target>:<target-port>
```

Forward SOCKS: the server on the pivot offers SOCKS5, and your client
listens on `<local-port>`:

```bash class=lab-concept
chisel server -p <port> --socks5
```

```bash class=lab-concept
chisel client --fingerprint <fingerprint> <pivot>:<port> <local-port>:socks
```

Reverse SOCKS: the server on your machine listens on port 1080, and the
traffic leaves from the pivot:

```bash class=lab-concept
chisel server -p <port> --reverse
```

```bash class=lab-concept
chisel client --fingerprint <fingerprint> <host>:<port> R:socks
```

Then point proxychains at the SOCKS port by adding this line to the
`[ProxyList]` section of its configuration file (replacing the default
`socks4 127.0.0.1 9050` entry):

```text
socks5 127.0.0.1 1080
```

```bash class=lab-concept
proxychains4 -q curl http://<internal-host>/
```

With a shared user on both sides:

```bash class=lab-concept
chisel server -p <port> --reverse --auth <user>:<password>
```

```bash class=lab-concept
chisel client --auth <user>:<password> --fingerprint <fingerprint> <host>:<port> R:socks
```

## Important parameters

| Side | Option | Meaning |
|---|---|---|
| server | `--port`, `-p` | Listening port (default: `PORT` variable, then 8080) |
| server | `--host` | Listening interface (default: `HOST` variable, then `0.0.0.0`) |
| server | `--reverse` | Allow clients to request `R:` remotes |
| server | `--socks5` | Allow clients to use the server's SOCKS5 proxy |
| server | `--auth <user:pass>` | One user with access to every remote |
| server | `--authfile <file>` | Users and the remotes each may use, from a JSON file |
| server | `--keyfile`, `--keygen` | Use or write a fixed SSH key, so the fingerprint stays the same |
| server | `--backend <url>` | Pass normal HTTP requests to another web server |
| client | `--fingerprint <fp>` | Accept only a server with this key fingerprint |
| client | `--auth <user:pass>` | Credentials sent to the server |
| client | `--proxy <url>` | Go out through an HTTP CONNECT or SOCKS5 proxy |
| both | `--keepalive` | Keepalive interval (default 25s; `0s` disables) |
| both | `-v` | Verbose logging |
| remote | `R:` | Reverse: the server listens, the client connects onwards |
| remote | `socks`, `udpsocks` | SOCKS5 (TCP only, or TCP and UDP) instead of a fixed target |

## Common mistakes

- Starting the server without `--reverse` and then requesting `R:`
  remotes, or without `--socks5` and then requesting `socks`.
- Expecting the reverse SOCKS port on the pivot; it opens on the server.
- Leaving forward listeners on `0.0.0.0` (the default local host), which
  exposes them to everyone who can reach the client.
- Skipping `--fingerprint`, which leaves the tunnel open to interception.
- Leaving `socks4 127.0.0.1 9050` in the proxychains file, so traffic goes
  to a port where nothing is listening.

## Detection opportunities

- **Network:** an HTTP request with `Upgrade: websocket` from an internal
  host to an unusual external address, followed by a long-lived connection
  whose payload begins with an SSH version string inside the WebSocket
  frames. TLS interception at the egress proxy makes this visible.
- **Host:** an unknown executable that opens a listener on port 1080 or
  makes many connections to internal hosts; command lines containing
  `client`, `R:socks` or `--reverse`.
- **EDR and antivirus:** most products detect the public chisel release
  binaries by signature.

## Mitigation

- Send servers' web access through an authenticating proxy with TLS
  inspection, and allow only known destinations.
- Application control on servers, so unapproved executables cannot run.
- Segment internal networks, so one host that can reach the internet cannot
  reach everything else.
