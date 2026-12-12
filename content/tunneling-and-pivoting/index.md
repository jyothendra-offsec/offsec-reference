---
title: Tunneling and pivoting
description: "How traffic is forwarded and proxied through a host that can reach networks you cannot: local, remote and dynamic forwards, which tool fits which situation (SSH, socat, proxychains, Windows built-ins, Ligolo-ng, chisel, Metasploit), and how defenders see each."
class: lab-concept
status: unverified
related:
  - tunneling-and-pivoting/ssh
  - tunneling-and-pivoting/ligolo-ng
  - tunneling-and-pivoting/chisel
  - information-gathering/index
  - tools/index
references:
  - attack-t1572
  - attack-t1090
  - proxychains-ng
---

A pivot is a host you can reach that can itself reach networks you cannot,
for example a web server with one interface on the internet and another in
an internal network. Tunnelling moves your traffic through it. Every
technique on these pages answers three questions: **which side listens**,
**which side makes the onward connection**, and **which side starts the
tunnel** (important when the pivot can only connect outwards).

## The three kinds of forward

- **Local forward:** a port opens on **your** machine; connections to it
  are carried to the pivot, which connects onwards to one internal service.
- **Remote forward:** a port opens on the **far** side of the tunnel
  (the SSH server or the chisel server); connections to it are carried
  back and made from the other end. Used to expose a service to the far
  side, or to build a tunnel from a pivot that can only connect out.
- **Dynamic forward (SOCKS):** a SOCKS proxy opens on your machine, and
  each connection names its own destination. Tools reach the whole
  internal network through it, directly or with proxychains. This is
  usually what you want for broad access. SOCKS carries TCP only, so
  `nmap` through it needs `-sT -Pn`.

Routing tools such as Ligolo-ng and sshuttle go further: they add routes on
your machine, so ordinary tools reach the internal network with no proxy
settings at all.

## Which tool when

| Situation | Use |
|---|---|
| SSH access to the pivot | [SSH forwards or sshuttle](ssh.md) |
| A single port to relay, no SSH | [socat or ncat](relays.md) |
| A tool that cannot use SOCKS | [proxychains-ng](relays.md) |
| Windows pivot, nothing to upload | [netsh portproxy, or the OpenSSH client](windows.md) |
| Windows pivot without OpenSSH, outbound SSH allowed | [Plink](windows.md) |
| A whole subnet, scanned with normal tools | [Ligolo-ng](ligolo-ng.md) |
| Only outbound web traffic allowed | [chisel reverse SOCKS](chisel.md) |
| A Meterpreter session already open | [Metasploit routes and socks_proxy](metasploit.md) |
| Only DNS or ICMP leaves the network | [Restricted egress](restricted-egress.md) (concepts and detection) |

## Reaching an internal web application

With a SOCKS proxy on `127.0.0.1:1080`, a browser can use it directly
(set a SOCKS5 proxy in the browser or a proxy extension), and command-line
tools can go through proxychains:

```bash class=lab-concept
proxychains4 -q curl -s http://<internal-host>/
```

For one application without SOCKS, a local SSH forward is simpler; then
browse to `http://127.0.0.1:8080/`:

```bash class=lab-concept
ssh -N -L 127.0.0.1:8080:<internal-host>:80 <user>@<jump-host>
```

## Pages in this section

- [SSH tunnels and sshuttle](ssh.md): local, remote and dynamic forwards,
  jump hosts, the Windows OpenSSH client and sshuttle.
- [Port relays and proxychains](relays.md): socat, ncat and proxychains-ng.
- [Pivoting through Windows hosts](windows.md): netsh portproxy, OpenSSH and
  Plink.
- [Ligolo-ng](ligolo-ng.md): routed access through a TUN interface, double
  pivots, listeners.
- [chisel](chisel.md): forwards and SOCKS over HTTP.
- [Metasploit routing and SOCKS](metasploit.md): autoroute, `route` and
  `socks_proxy`.
- [Restricted egress](restricted-egress.md): DNS, ICMP and HTTP tunnels as
  concepts, with detection.

## Detection, in short

Tunnels show up as long-lived connections from internal hosts to unusual
outside addresses, as new listening ports on servers, and as one host
suddenly connecting to many internal hosts. Each page lists the specific
signs and the logs that record them. Egress filtering, segmentation and
application control on servers are the common mitigations.

## Sources

This section migrates chapters 9 ("Port Redirection and Manual Tunneling")
and 10 ("Tunneling Through Tools") of the OSCP notes, chapter 6
("Pivoting") of the OSEP notes, and the repository's earlier
`tunneling/tunneling-pivoting.md`. Corrections to the notes are stated on
the page where the topic appears. Ligolo-ng and chisel were checked against
their source code and README; their binaries were not run. The SSH, socat,
ncat, proxychains and Plink commands were run in a lab.
