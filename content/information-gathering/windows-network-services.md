---
title: Windows network services
description: Enumerate MSRPC, NetBIOS and SMB — RPC endpoints, null and guest sessions, shares, users and groups over SAMR and LSA, SMB signing and protocol versions.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §4
related:
  - information-gathering/directory-services
  - active-directory/enumeration
  - active-directory/netexec
  - active-directory/lateral-movement
  - credentials/ntlm
references:
  - attack-t1135
  - attack-t1087-002
  - attack-t1021-002
  - samba-smbclient
  - samba-rpcclient
  - ms-smb-signing
  - ms-smb-hardening
  - ms-smbv1
  - samba-cve-2017-7494
  - ms-event-5145
  - nmap-nsedoc
---

## Overview

Windows hosts expose management interfaces over Microsoft RPC: the endpoint
mapper on 135/TCP (and RPC over HTTP on 593), and named pipes carried over SMB
on 445/TCP (or NetBIOS session service on 139/TCP). Through these, an
unauthenticated or low-privileged client can sometimes list shares, users,
groups and the password policy. Domain controllers and file servers are the
richest targets, and Samba servers on Linux answer the same queries.

## Purpose

- Identify the host's name, domain, OS build and SMB dialects.
- Check whether null (anonymous) or guest sessions are allowed, and what
  they can read.
- List shares and their permissions for the accounts in scope.
- Enumerate users, groups and the domain password policy before any password
  testing, so lockout thresholds are known.
- Record SMB signing and SMBv1 status: both drive relay and legacy-protocol
  findings.

## Technical explanation

### MSRPC and the endpoint mapper

RPC services register interfaces (identified by UUIDs) with the endpoint
mapper on port 135. Querying it lists each interface and the dynamic port or
named pipe it listens on. The list shows which services run (print spooler,
scheduler, DCOM) without logging in.

### NetBIOS

NetBIOS name service (137/UDP) returns the host's NetBIOS name, workgroup or
domain, and the logged-in user names on older systems. `nbtscan` queries a
whole range at once.

### SMB sessions

An SMB client authenticates in one of three ways during enumeration:

| Session | Credentials | Typically allows |
|---|---|---|
| Null | Empty user and password | Share list and SAMR/LSA queries on old or misconfigured hosts |
| Guest | `guest` with an empty password | Read access to shares granted to Everyone or Guests |
| Authenticated | A domain or local account | Whatever the account's rights allow |

Modern Windows restricts anonymous access (`RestrictAnonymous`,
`RestrictNullSessAccess`), but legacy systems, NAS devices and Samba servers
often still allow it.

### SAMR and LSA over named pipes

`rpcclient` speaks the SAMR (accounts) and LSA (policy and SIDs) protocols over
the `\pipe\samr` and `\pipe\lsarpc` named pipes. With a session that is
allowed to query them it lists users and groups, reads account details and
the password policy, and translates between names and SIDs. Relative IDs
(RIDs) are shown in hexadecimal: `0x1f4` (500) is the built-in Administrator.
*RID cycling* walks a range of RIDs and resolves each one to a name; it works
when name lookup is allowed even though listing is not.

### Shares

Default administrative shares (`C$`, `ADMIN$`, `IPC$`) exist on every Windows
host and need administrator rights. Custom shares are where data is exposed:
scripts with embedded passwords, backups, configuration files. On domain
controllers, `SYSVOL` and `NETLOGON` are readable by all domain users; see
[Group policy](../active-directory/group-policy.md) for what to look for
there.

### Signing and dialects

SMB signing protects sessions from tampering and is what stops NTLM relay to
SMB. Domain controllers require it by default. Windows 11 24H2 (except Home)
requires it for inbound and outbound connections and Windows Server 2025 for
outbound connections; older clients and servers often only *enable* it. SMBv1 is deprecated and should be disabled
everywhere.

### What follows enumeration

With administrator credentials, SMB and RPC also allow remote command
execution: tools in the Impacket and NetExec families create a service
(PsExec style), a WMI process or a scheduled task. These are covered as
concepts with their detections on
[Lateral movement](../active-directory/lateral-movement.md). Changing another
account's password over SAMR (`setuserinfo2` with information class 23) is an
abuse of delegated rights, covered on [ACL abuse](../active-directory/acl-abuse.md).
MS17-010 (EternalBlue) is a historical SMBv1 vulnerability: detect it with
the `smb-vuln-ms17-010` NSE script and see
[Vulnerable components](../web-security/vulnerable-components.md) for how to
handle known exploits.

## Relevant tools

| Tool | Use |
|---|---|
| [Nmap](tool:nmap) | `smb-os-discovery`, `smb-protocols`, `smb2-security-mode`, `smb-enum-shares`, `smb-enum-users`, `msrpc-enum`, `nbstat` |
| [smbclient](tool:smbclient) | List shares and browse them |
| [SMBMap](tool:smbmap) | Share permissions for a session, recursive listings |
| [rpcclient](tool:rpcclient) | SAMR and LSA queries |
| [enum4linux-ng](tool:enum4linux-ng) | Runs the above checks in one pass |
| [nbtscan](tool:nbtscan) | NetBIOS names across a range |
| [Impacket](tool:impacket) | `rpcdump.py`, `lookupsid.py` |
| [NetExec](tool:netexec) | SMB fingerprinting and share listing across a range |
| [ngrep](tool:ngrep) | Read SMB banners in captured traffic |

## Safe technical references

### Host identity, dialects and signing

```bash
nmap -p 139,445 --script smb-os-discovery,smb-protocols,smb2-security-mode <target>
sudo nbtscan -r <cidr>
nxc smb <cidr>
```

`nxc smb` prints each host's name, domain, OS build and whether signing is
required. To produce the list of hosts that do not require signing for a
remediation ticket:

```bash
nxc smb <cidr> --gen-relay-list scans/smb-signing-not-required.txt
```

### Known SMB vulnerabilities

`smb-vuln-ms17-010` is in Nmap's `safe` category and only inspects the
server's responses:

```bash
nmap -p 445 --script smb-vuln-ms17-010 <target>
```

The other `smb-vuln-*` scripts are in the `intrusive` category, and several
are also `dos` or `exploit`. `smb-vuln-cve-2017-7494` (SambaCry) uploads a
shared library to a writable share and asks the server to load it, even with
`check-version`. For SambaCry, compare the Samba version reported by
`smb-os-discovery` with the
[Samba advisory](https://www.samba.org/samba/security/CVE-2017-7494.html) and
the distribution's package version (distributions backport the fix without
changing the upstream version number). Then check whether any share is writable.

### RPC endpoints

```bash
nmap -p 135 --script msrpc-enum <target>
rpcdump.py <target>
```

### Null and guest sessions

```bash
smbclient -L //<target>/ -N
smbmap -H <target>
smbmap -H <target> -u guest -p ''
nxc smb <target> -u '' -p '' --shares
nxc smb <target> -u guest -p '' --shares
enum4linux-ng -A <target> -oY scans/<host>-enum4linux
```

### SAMR and LSA queries with rpcclient

Run single commands with `-c`, or open an interactive session and type them:

```bash
rpcclient -U '' -N <target> -c 'srvinfo'
rpcclient -U '' -N <target> -c 'enumdomusers'
rpcclient -U '<domain>/<user>' <target> -c 'querydominfo;getdompwinfo'
```

| Command | Returns |
|---|---|
| `srvinfo` | Server name, OS version, server type |
| `enumdomains`, `querydominfo` | Domains on the server; domain statistics and policy |
| `getdompwinfo` | Minimum password length and complexity flags |
| `enumdomusers`, `queryuser <rid>` | User list with RIDs; one user's details |
| `queryusergroups <rid>` | Groups of a user |
| `enumdomgroups`, `querygroup <rid>`, `querygroupmem <rid>` | Groups, one group's details, its members |
| `enumalsgroups builtin` / `domain` | Local (alias) groups |
| `queryaliasmem builtin <rid>` | Members of a local group, for example `0x220` (Administrators) |
| `lsaquery` | Domain name and SID |
| `lookupnames <name>`, `lookupsids <sid>` | Name to SID and back |
| `queryuseraliases builtin <sid>` / `domain <sid>` | Local (alias) groups the SID belongs to |
| `lsaenumsid` | SIDs known to the LSA (needs rights) |
| `netshareenumall` | All shares, including hidden ones |
| `dsroledominfo`, `dsenumdomtrusts` | Machine role; domain trusts |
| `enumprinters` | Printers shared by the host |

RID cycling with an authorized account, and with NetExec:

```bash
lookupsid.py '<domain>/<user>'@<target>
nxc smb <target> -u <user> -p '<password>' --rid-brute
```

### Browse and copy share contents

List a share recursively, then download a folder for offline review (only
data the scope allows you to copy):

```bash
smbmap -H <target> -u <user> -d <domain> -r '<share>'
smbclient //<target>/<share> -U '<domain>/<user>' -c 'recurse ON; prompt OFF; ls'
smbclient //<target>/<share> -U '<domain>/<user>' -c 'recurse ON; prompt OFF; mget *'
```

Inside an interactive `smbclient` session, `timeout 100` raises the per-
operation timeout (in seconds) for large files.

Mount a share read-only on Linux (`mount.cifs` prompts for the password):

```bash
sudo mount -t cifs -o ro,username=<user>,domain=<domain> //<target>/<share> /mnt/<share>
```

From Windows:

```cmd
net view \\<target> /all
net use \\<target>\IPC$ "" /user:""
```

### Banners in captured traffic

```bash
sudo ngrep -i -d <interface> 's.?a.?m.?b.?a.*[[:digit:]]' port 139
```

The pattern matches the Samba version string in NetBIOS session traffic.

## Important parameters

| Parameter | Tool | Meaning |
|---|---|---|
| `-N`, `-U ''` | smbclient, rpcclient | No password; empty user (null session) |
| `-L //<host>/` | smbclient | List shares |
| `-c '<cmds>'` | smbclient, rpcclient | Run semicolon-separated commands and exit |
| `-m SMB2` | smbclient | Highest dialect to negotiate |
| `-H`, `-u`, `-p`, `-d`, `-r` | smbmap | Host, user, password, domain, recursive listing |
| `--shares`, `--users`, `--pass-pol`, `--rid-brute` | nxc smb | Shares, users, password policy, RID cycling |
| `--gen-relay-list <file>` | nxc smb | Hosts without required signing |
| `-A`, `-oY` | enum4linux-ng | All simple checks; YAML output |
| `-r` | nbtscan | Use source port 137 |

## Common mistakes

- Testing a null session with `-u '' -p ''` but no `-N` in `smbclient`, so the
  client prompts for a password and the check hangs.
- Confusing hexadecimal and decimal RIDs: `queryuser 0x1f4` and
  `queryuser 500` are the same account.
- Downloading whole shares with `mget *`. Copy only what the scope allows and
  record what you took.
- Reading "message signing enabled but not required" as safe. Only
  *required* signing stops relay.
- Using the older `enum4linux` (Perl) output without checking errors: it hides
  failures; `enum4linux-ng` reports them.
- Running `smb-brute` or `--psexec` options from old notes: they guess
  passwords or execute code, which is not enumeration.
- Running `--script "smb-vuln-*"` with `--script-args unsafe=1`, as the source
  notes do. The pattern pulls in scripts from the `dos` and `exploit`
  categories, and `unsafe=1` enables checks that can crash the service. Run
  only named scripts whose categories you have checked.

## Detection opportunities

- Event 4624 logon type 3 with `ANONYMOUS LOGON`, and 4625 failures from one
  source to many hosts.
- Event 5145 (detailed file share auditing) shows which share paths a client
  touched, including `IPC$` access to `samr` and `lsarpc`.
- Event 4661 (SAM object handle requested) and 4799 (local group membership
  enumerated) when auditing is enabled.
- Microsoft Defender for Identity alerts on SAMR reconnaissance and account
  enumeration.
- Network sensors flag SMBv1 negotiation and bursts of `lsarpc` LookupSids
  calls (RID cycling).

## Mitigation

- Disable anonymous enumeration: *Network access: Do not allow anonymous
  enumeration of SAM accounts and shares* and *Restrict clients allowed to
  make remote calls to SAM*.
- Require SMB signing on clients and servers; disable SMBv1.
- Block 135, 139 and 445 between user workstations and from untrusted
  networks; workstations rarely need to accept SMB from each other.
- Review share and NTFS permissions, especially Everyone and Authenticated
  Users entries, and remove credentials from scripts on shares.
- Turn on file share and SAM auditing on servers that hold sensitive data.
