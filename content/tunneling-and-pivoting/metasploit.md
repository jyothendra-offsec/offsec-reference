---
title: Metasploit routing and SOCKS
description: How Metasploit routes module traffic through an existing Meterpreter session with the autoroute module and the route command, and exposes those routes to other tools through the socks_proxy module; the options checked against the module source, and the notes' SUBNET and NETMASK settings that the default command ignores.
class: lab-concept
status: unverified
origin: OSEP notes 6.2
related:
  - tunneling-and-pivoting/index
  - tunneling-and-pivoting/ligolo-ng
  - tunneling-and-pivoting/chisel
  - tunneling-and-pivoting/relays
references:
  - msf-autoroute
  - msf-socks-proxy
  - metasploit-docs
  - proxychains-ng
  - attack-t1090
---

## Overview

Metasploit keeps its own routing table. A route says "connections to this
network go through session N". Modules that open TCP connections follow
it, so scanners and exploits run from your machine reach hosts that only
the session's host can reach. The `auxiliary/server/socks_proxy` module
makes the same routes available to programs outside Metasploit, through
a SOCKS proxy on your machine.

This page was checked against the source of
`post/multi/manage/autoroute`, `auxiliary/server/socks_proxy` and the
console's `route` command on the Metasploit Framework master branch.

The OSEP notes (6.2) give the steps. One correction:

- **`SUBNET` and `NETMASK` do nothing with the default command.** The
  autoroute module's `CMD` option defaults to `autoadd`, which reads the
  session's routing table and interface list and adds every routable
  network it finds; only `CMD add` uses `SUBNET` and `NETMASK`. The output
  in the notes ("Searching for subnets to autoroute", then routes for
  169.254.0.0/16 and 172.19.176.0/20) is `autoadd` at work, not the
  subnet that was set. To add one network, set `CMD add`.

`NETMASK` accepts either dotted form (`255.255.255.0`) or CIDR form (`/24`);
the module converts the second. Anything else falls back to
`255.255.255.0`.

## Purpose

- Run Metasploit modules against networks reachable only from a host where
  you have a Meterpreter session.
- Let other tools use the same path through a SOCKS proxy.
- Recognise this kind of pivoting from the pivot host's side.

## Technical explanation

### Routes

Routes live in the Metasploit process on your machine, not on the pivot.
When a module connects to an address covered by a route, Metasploit asks
the Meterpreter session to open the connection, and the pivot host makes
it. The pivot's own routing table and firewall are untouched.

The autoroute module works only with Meterpreter sessions (its
`SessionTypes` is `meterpreter`). Its `CMD` option takes:

| `CMD` | Effect |
|---|---|
| `autoadd` (default) | Add routes for the networks in the session's routing table and interface list |
| `add` | Add a route for `SUBNET` and `NETMASK` |
| `delete` | Delete the route for `SUBNET`/`NETMASK`, or all routes if `SUBNET` is empty |
| `print` | Show the routing table |
| `default` | Add a default route, so all traffic not otherwise routed goes through the session |

The console's `route` command manages the same table directly:
`route add <cidr> <session>`, `route remove`, `route get <host>`,
`route flush` and `route print` (the default with no arguments).

### The SOCKS proxy

`auxiliary/server/socks_proxy` runs as a background job and listens on
`SRVHOST:SRVPORT`. Connections it accepts are made through Metasploit's
routing, so a tool pointed at the proxy reaches the routed networks.
`VERSION` is `5` (default) or `4a`; SOCKS5 can require `USERNAME` and
`PASSWORD`. `SRVHOST` defaults to `0.0.0.0`, which exposes the proxy to
anyone who can reach your machine; set it to `127.0.0.1`.

## Relevant tools

- [Metasploit Framework](tool:metasploit-framework).
- [proxychains-ng](tool:proxychains-ng), to send other tools through the
  SOCKS proxy.

## Safe technical references

In `msfconsole`, with a Meterpreter session open. Add one network:

```text
use post/multi/manage/autoroute
set SESSION <id>
set CMD add
set SUBNET <network-address>
set NETMASK /24
run
```

Or let the module find the networks itself:

```text
use post/multi/manage/autoroute
set SESSION <id>
set CMD autoadd
run
```

The same with the `route` command, and checking which route a host would
use:

```text
route add <internal-cidr> <id>
route get <internal-host>
route print
```

Start a SOCKS proxy on your own loopback only:

```text
use auxiliary/server/socks_proxy
set SRVHOST 127.0.0.1
set SRVPORT 1080
set VERSION 5
run
jobs
```

Point proxychains at it by putting this line in the `[ProxyList]` section
of its configuration file:

```text
socks5 127.0.0.1 1080
```

Remove the routes and stop the proxy when finished:

```text
route flush
jobs -K
```

## Important parameters

| Module or command | Option | Meaning |
|---|---|---|
| autoroute | `SESSION` | Meterpreter session to route through |
| autoroute | `CMD` | `autoadd` (default), `add`, `delete`, `print`, `default` |
| autoroute | `SUBNET` | Network address; used by `add` and `delete` only |
| autoroute | `NETMASK` | Dotted or `/nn` (default `255.255.255.0`); used by `add` and `delete` only |
| socks_proxy | `SRVHOST` | Listening address (default `0.0.0.0`) |
| socks_proxy | `SRVPORT` | Listening port (default 1080) |
| socks_proxy | `VERSION` | `5` (default) or `4a` |
| socks_proxy | `USERNAME`, `PASSWORD` | Credentials required by the SOCKS5 listener |
| console | `route add/remove/get/flush/print` | Manage the routing table by hand |
| console | `jobs`, `jobs -K` | List background jobs; stop them all |

## Common mistakes

- Setting `SUBNET` and `NETMASK` but leaving `CMD` at `autoadd`, then
  wondering why other networks were added.
- Using a non-Meterpreter shell session; autoroute needs Meterpreter.
- Leaving `SRVHOST` at `0.0.0.0`.
- A proxychains line whose version does not match the module's `VERSION`
  (a `socks4` line for a version 5 listener).
- Forgetting that the routes vanish when the session dies, so tools then
  fail with connection errors rather than reaching the wrong host.

## Detection opportunities

- **Host (pivot):** the process hosting Meterpreter opens connections to
  many internal hosts and ports in a short time. In Sysmon, Event ID 3
  (network connection) shows this per process.
- **Network:** a single long-lived session from the pivot to an outside
  address, while the pivot's internal traffic increases at the same
  moments.
- **EDR and antivirus:** Meterpreter payloads and their in-memory
  behaviour are detected by most products.

## Mitigation

- Egress filtering, so a compromised server cannot hold a session to an
  arbitrary outside address.
- Internal segmentation and host firewalls, so one host cannot reach every
  internal network.
- Alerting on hosts that suddenly connect to many internal addresses.
