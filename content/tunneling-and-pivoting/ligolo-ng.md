---
title: Ligolo-ng
description: How Ligolo-ng turns an agent on a pivot host into a routed network interface on your machine, the proxy and agent options and console commands checked against the source, double pivots, reaching the agent's own localhost through 240.0.0.0/4, listeners for traffic back to you, and the notes' errors about certificates and the -port option.
class: lab-concept
status: unverified
origin: tunneling/tunneling-pivoting.md §2
related:
  - tunneling-and-pivoting/index
  - tunneling-and-pivoting/chisel
  - tunneling-and-pivoting/ssh
  - defense-evasion/security-control-bypass
references:
  - ligolo-ng
  - ligolo-ng-docs
  - attack-t1572
  - attack-t1090
---

## Overview

Ligolo-ng has two parts: a **proxy** that runs on your machine and an
**agent** that runs on the pivot. The agent connects out to the proxy over
TLS. On your side, the proxy feeds a TUN interface; you add routes for the
pivot's networks to that interface, and from then on ordinary tools (nmap
connect scans, browsers, database clients) reach those networks without
proxychains. The agent needs no administrator rights, because it opens
normal sockets on the pivot rather than raw packets.

This page was checked against the Ligolo-ng source on its master branch
(the proxy and agent `main.go` and the console command definitions). The
binaries were not run for this page.

The OSCP notes (10.1) and OSEP notes (6.1) describe the same steps.
Corrections:

- **`-selfcert` does not mean clear text.** It makes the proxy generate a
  self-signed certificate; the tunnel is still TLS. What weakens it is
  `-ignore-cert` on the agent, which skips verification of that certificate
  (the source calls it "dangerous, only for debug purposes"). Use
  `-accept-fingerprint` with the fingerprint that the proxy console's
  `certificate_fingerprint` command shows instead.
- **The proxy has no `-port` option.** The listening address is
  `-laddr`, default `0.0.0.0:11601`.
- `sudo ip add route` in the double-pivot step is a typo for
  `sudo ip route add`.
- Recent versions create interfaces and routes from the console
  (`interface_create`, `route_add`, `autoroute`), so the manual `ip tuntap`
  steps are optional.

OSEP 6.1.7 to 6.1.10 cover getting the agent past antivirus, AppLocker and
PowerShell Constrained Language Mode: rebuilding it with a hard-coded
address, loading it through MSBuild, and converting it to shellcode for an
in-memory loader. Those are security-control bypasses and are covered as
concepts in [Security control bypass](../defense-evasion/security-control-bypass.md),
[Antivirus and EDR](../defense-evasion/antivirus-and-edr.md) and
[Process injection](../defense-evasion/process-injection.md).

## Purpose

- Reach a whole internal network through a pivot as if routed.
- Chain pivots (double and triple pivots).
- Reach services that listen only on the pivot's localhost.
- Recognise the agent and its traffic.

## Technical explanation

### Sessions, tunnels and interfaces

Each agent that connects becomes a session. In the proxy console,
`session` selects one, and `tunnel_start` (alias `start`) starts relaying
its traffic to a TUN interface (`--tun <name>`, default `ligolo`). Routes
decide which destinations go into which interface: one interface and set
of routes per pivot.

### The 240.0.0.0/4 range

Connections to any address in 240.0.0.0/4 are redirected by the agent to
its own 127.0.0.1 (the source names this the "magic IP"). Adding a route
for `240.0.0.1/32` to the interface lets you reach services bound only to
the pivot's loopback, such as a database or admin panel, at `240.0.0.1`.

### Listeners

`listener_add --addr <agent-ip:port> --to <your-ip:port> --tcp` makes the
agent listen on the pivot and relay connections to your machine. It serves
two purposes in the notes: chaining a second agent through the first
(double pivot), and letting internal hosts reach a service on your machine,
such as a file server.

### Double pivot

1. With the first agent's tunnel running, add a listener on the first
   pivot that relays its port 11601 to your proxy's port 11601.
2. Start the second agent on the second pivot, connecting to the first
   pivot's address and port 11601.
3. Select the new session, start its tunnel on a second interface, and add
   the routes for the networks behind the second pivot to that interface.

## Relevant tools

- [Ligolo-ng](tool:ligolo-ng).
- [chisel](tool:chisel), an alternative that offers SOCKS and port
  forwards over HTTP rather than routing.

## Safe technical references

On your machine: create the TUN interface for your user (needed only if
you do not use `interface_create`):

```bash class=lab-concept
sudo ip tuntap add user <user> mode tun ligolo
sudo ip link set ligolo up
```

Start the proxy with a generated self-signed certificate, on the default
address `0.0.0.0:11601`:

```bash class=lab-concept
./proxy -selfcert
```

On the pivot, start the agent and pin the proxy's certificate fingerprint
(shown by `certificate_fingerprint` in the proxy console):

```bash class=lab-concept
./agent -connect <host>:11601 -accept-fingerprint <fingerprint>
```

In the proxy console, select the session and start the tunnel; then on
your machine, add a route for the pivot's internal network:

```text
session
tunnel_start --tun ligolo
```

```bash class=lab-concept
sudo ip route add <internal-cidr> dev ligolo
```

Reach services on the pivot's own loopback:

```bash class=lab-concept
sudo ip route add 240.0.0.1/32 dev ligolo
```

Console commands for the rest of the steps (checked in the source):

```text
listener_add --addr 0.0.0.0:11601 --to 127.0.0.1:11601 --tcp
listener_list
listener_stop
interface_create --name ligolo_double
route_add --name ligolo_double --route <internal-cidr>
tunnel_list
tunnel_stop
```

## Important parameters

| Component | Option or command | Meaning |
|---|---|---|
| proxy | `-laddr <ip:port>` | Listening address (default `0.0.0.0:11601`); prefix `http(s)://` for WebSocket |
| proxy | `-selfcert`, `-selfcert-domain` | Generate a self-signed certificate (TLS is still used) |
| proxy | `-autocert`, `-certfile`, `-keyfile` | Let's Encrypt, or your own certificate |
| agent | `-connect <host:port>` | The proxy to connect to |
| agent | `-accept-fingerprint <sha256>` | Accept only this certificate |
| agent | `-ignore-cert` | Skip certificate checks (debugging only) |
| agent | `-proxy <url>` | Go out through an HTTP or SOCKS proxy |
| agent | `-retry`, `-reconnect` | Retry the first connection; reconnect after loss (on by default) |
| console | `session`, `tunnel_start --tun`, `tunnel_stop` | Choose an agent; start or stop its tunnel |
| console | `listener_add --addr --to --tcp/--udp` | Relay from the agent to you |
| console | `interface_create`, `route_add`, `autoroute` | Manage interfaces and routes from the console |

## Common mistakes

- Treating `-selfcert` as "no encryption" and adding `-ignore-cert`
  everywhere.
- Starting the tunnel without adding routes, or adding routes to the wrong
  interface in a double pivot.
- Routing a network that overlaps your own LAN or VPN, which breaks your
  connectivity.
- Leaving the proxy listening on all interfaces outside a lab.
- Leaving agents and listeners running after the test.

## Detection opportunities

- **Network:** a long-lived TLS connection from an internal host to an
  outside address on port 11601 (the default) or any unusual port, with a
  certificate issued to "ligolo" (the default `-selfcert-domain`) or
  another self-signed name.
- **Host:** an unknown executable that opens many outbound connections to
  internal hosts in a short time (scanning through the tunnel), and
  listeners on the pivot added with `listener_add`.
- **EDR and antivirus:** most products detect the public Ligolo-ng agent
  binaries by signature.

## Mitigation

- Egress filtering: servers should reach the internet only through proxies
  that inspect TLS and allow known destinations.
- Application control to stop unapproved executables on servers.
- Segmentation so that one pivot cannot reach every internal network.
