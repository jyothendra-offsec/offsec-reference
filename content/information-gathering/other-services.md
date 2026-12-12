---
title: Other network services
description: Enumerate ONC RPC (111), NFS (2049), SNMP (161/UDP), Redis (6379), Aerospike (3000–3003) and unidentified ports — what each exposes without credentials and how to read it safely.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §4
related:
  - information-gathering/network-scanning
  - linux-security/file-permissions
  - database-security/index
  - information-gathering/vulnerability-scanning
references:
  - attack-t1046
  - attack-t1135
  - rfc-1057
  - rfc-3414
  - man-exports
  - man-showmount
  - netsnmp-snmpwalk
  - netsnmp-snmpbulkwalk
  - netsnmp-snmpd-conf
  - redis-security
  - nvd-cve-2020-13151
  - nmap-nsedoc
---

## Overview

Beyond remote access, Windows and mail services, scans often find services
that were never meant to be reachable: the ONC RPC portmapper and NFS on Unix
file servers, SNMP on network devices and servers, in-memory data stores such
as Redis, and custom or unidentified listeners. Many of them have weak or no
authentication by default.

## Purpose

- Find file shares exported to everyone (NFS) and the RPC services behind
  them.
- Read device and host details from SNMP with default community strings.
- Identify data stores that accept unauthenticated connections.
- Fingerprint services Nmap could not identify, without sending commands
  that change state.

## Technical explanation

### ONC RPC portmapper (111)

The portmapper (rpcbind) maps RPC program numbers to ports. Listing it shows
which RPC services run: `nfs`, `mountd`, `nlockmgr`, `status`, NIS and
others. It is the first step to NFS enumeration.

### NFS (2049)

NFS exports directories to clients listed in `/etc/exports`. Exports to `*`
or to whole networks are readable by anyone who can reach the server. NFSv3
trusts the client's numeric user and group IDs (`AUTH_SYS`), so a client can
present any UID; `root_squash` maps UID 0 to `nobody`, and
`no_root_squash` disables that protection. How that becomes local privilege
escalation is covered on [File permissions](../linux-security/file-permissions.md).

### SNMP (161/UDP)

SNMP v1 and v2c authenticate with a plain-text *community string*; `public`
(read) and `private` (read-write) are common defaults. A readable community
exposes the system description, interfaces, routing table, listening ports,
running processes, installed software and, on Windows, local user names.
SNMPv3 adds user-based authentication and encryption. Net-SNMP's `extend`
directive runs configured commands and returns their output through
`NET-SNMP-EXTEND-MIB`; a write community that can change these settings
amounts to remote command execution, so a write community is a critical
finding.

| OID | Information (MIB) |
|---|---|
| `1.3.6.1.2.1.1` | System description, name, contact, uptime (SNMPv2-MIB) |
| `1.3.6.1.2.1.25.1.6.0` | Number of processes (HOST-RESOURCES-MIB) |
| `1.3.6.1.2.1.25.4.2.1.2` | Running program names |
| `1.3.6.1.2.1.25.4.2.1.4` | Program paths |
| `1.3.6.1.2.1.25.2.3.1.4` | Storage allocation units |
| `1.3.6.1.2.1.25.6.3.1.2` | Installed software |
| `1.3.6.1.2.1.6.13.1.3` | TCP local ports (TCP-MIB) |
| `1.3.6.1.4.1.77.1.2.25` | Windows user accounts (LanMgr MIB) |

### Redis (6379)

Redis listens without authentication unless `requirepass` or ACLs are set,
and since version 3.2 *protected mode* refuses outside connections when no
password is configured. An open instance exposes its data and its
configuration. The `CONFIG SET`, `SLAVEOF`/`REPLICAOF` and `MODULE LOAD`
commands can write files or load code, which is why unauthenticated Redis is
treated as remote code execution. Enumeration stays with read commands such
as `INFO`.

### Aerospike (3000–3003)

Port 3003 is Aerospike's info port, which answers plain-text commands such as
`version`, `build`, `namespaces` and `statistics`. The same port also
accepts commands that change the cluster, such as `config-set`, `log-set`,
`truncate`, `truncate-namespace` and `sindex-delete`. The source notes list
them all as "information gathering"; send only read commands. CVE-2020-13151 let
unauthenticated users of affected Community Edition releases (see the NVD
entry for versions) run code through Lua user-defined functions on the
service port (3000). Report the version and
check it against the advisory; see
[Vulnerable components](../web-security/vulnerable-components.md).

### Unidentified ports

When Nmap reports `unknown` or a fingerprint it cannot match, connect and read
the banner. Many custom services print a usage line or answer `help`. Read
the help text before sending anything else; commands named `shutdown`,
`config-set` or similar change the service.

## Relevant tools

| Tool | Use |
|---|---|
| [Nmap](tool:nmap) | `rpcinfo`, `nfs-showmount`, `nfs-ls`, `nfs-statfs`, `snmp-info`, `snmp-processes`, `snmp-win32-users`, `redis-info` |
| [rpcinfo](tool:rpcinfo) | List RPC programs |
| [showmount](tool:showmount) | List NFS exports and their allowed clients |
| [snmpwalk](tool:snmpwalk) | Walk an SNMP subtree |
| [snmpbulkwalk](tool:snmpbulkwalk) | Walk a subtree with GETBULK (v2c/v3), faster on large tables |
| [snmp-check](tool:snmp-check) | One report of system, network, process and software details |
| [onesixtyone](tool:onesixtyone) | Community string guessing across hosts (described, not shown) |
| [redis-cli](tool:redis-cli) | Redis client |
| [netcat](tool:netcat) | Banner grabbing on unknown ports |

## Safe technical references

### RPC and NFS

```bash
rpcinfo -p <target>
nmap -sV -p 111 --script rpcinfo <target>
showmount -e <target>
nmap -p 111,2049 --script nfs-showmount,nfs-ls,nfs-statfs <target>
```

Mount an export read-only to review it (NFSv3 shown; use the version the
server offers):

```bash
sudo mount -t nfs -o ro,vers=3,nolock <target>:<export> /mnt/<export>
```

### SNMP

Find hosts with SNMP open, then walk the system subtree with a community
string you have confirmed:

```bash
sudo nmap -sU --open -p 161 <cidr> -oG scans/snmp.gnmap
snmpwalk -v 2c -c <community> <target> 1.3.6.1.2.1.1
snmpwalk -v 2c -c <community> <target> 1.3.6.1.2.1.25.4.2.1.2
snmpwalk -v 2c -c <community> <target> NET-SNMP-EXTEND-MIB::nsExtendOutputFull
sudo nmap -sU -p 161 --script snmp-info,snmp-processes,snmp-win32-users <target>
snmpbulkwalk -v 2c -c <community> <target> 1.3.6.1.2.1.25.4.2.1.2
snmp-check -c <community> <target>
```

### Redis

```bash
nmap -p 6379 --script redis-info <target>
redis-cli -h <target> -p 6379 INFO server
redis-cli -h <target> -p 6379 --user <user> --pass '<password>' INFO keyspace
```

### Aerospike info port

```bash
printf 'version\n' | nc -nv -w 3 <target> 3003
```

### Unknown ports

```bash
nmap -sV --version-intensity 9 -p <port> <target>
nc -nv -w 5 <target> <port>
```

## Important parameters

| Parameter | Meaning |
|---|---|
| `rpcinfo -p` | Query the portmapper for registered programs |
| `showmount -e` | Export list with allowed clients |
| `mount -o ro,vers=3,nolock` | Read-only, NFS version 3, no remote locking |
| `snmpwalk -v 1|2c|3 -c <community>` | Protocol version and community string |
| `snmpwalk ... <oid>` | Walk only this subtree |
| `redis-cli -h -p --user --pass` | Host, port, ACL user and password |
| `--version-intensity 9` | Try every Nmap version probe |

## Common mistakes

- Mounting NFS read-write during enumeration. Use `ro` unless writing is in
  scope.
- Walking SNMP from the root (`.1`) on large devices; it can take minutes.
- Running `snmpbulkwalk -v 1`: GETBULK was added in SNMPv2, so the tool
  refuses version 1 ("Cannot send V2 PDU on V1 session"). Use `snmpwalk` for
  v1 agents.
  Walk the subtrees you need.
- Running Redis commands from cheat sheets (`CONFIG SET`, `FLUSHALL`,
  `SHUTDOWN`, `SLAVEOF`) on a production instance. They change or destroy
  data.
- Script names from old notes: Nmap has no `redis-rce`, `nfs-secure` or
  `nfs-client` scripts.
- Treating `nc` output as the whole truth: some services wait for the client
  to speak first; `nmap -sV` sends many probes to fingerprint them.

## Detection opportunities

- rpcbind and mountd log mount requests (`rpc.mountd: authenticated mount
  request`) in syslog.
- SNMP agents can log authentication failures (bad community) and send
  authentication-failure traps; NetFlow shows UDP/161 from unexpected
  sources.
- Redis logs client connections at `verbose` level; `CLIENT LIST` and the
  slow log show unusual commands; `CONFIG SET` of `dir` or `dbfilename` is a
  strong signal of abuse.
- Any connection to these ports from user networks or the internet is worth
  an alert in most environments.

## Mitigation

- NFS: export only to named hosts, keep `root_squash`, use NFSv4 with
  Kerberos (`sec=krb5p`) for sensitive data, and firewall 111 and 2049.
- SNMP: disable v1 and v2c, use SNMPv3 with `authPriv`, remove default
  communities, and restrict the agent to management networks.
- Redis: bind to localhost or a private interface, keep protected mode on,
  set ACL users with strong passwords, rename or disable dangerous
  commands, and run Redis as an unprivileged user.
- Aerospike and other data stores: upgrade past published advisories and
  restrict their ports to application servers.
- Close or firewall every service that is not in the asset inventory.
