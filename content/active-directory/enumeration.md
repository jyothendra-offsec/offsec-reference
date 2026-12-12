---
title: Enumeration
description: Unauthenticated recon against a domain controller, then full enumeration with any valid domain credential — users, groups, computers, shares and password policy — with the source notes' tool errors corrected.
class: assessment
status: unverified
origin: privilege-escalation/active-directory-privesc.md §1-2, §15
related:
  - active-directory/index
  - active-directory/ldap
  - active-directory/bloodhound-and-powerview
  - active-directory/roasting
  - information-gathering/index
references:
  - bloodhound
  - attack-t1087-002
  - attack-t1069-002
  - attack-t1018
---

## Overview

Domain enumeration has two phases with very different signal: what is
visible with no credential at all, and what opens up once any valid domain
account is in hand, however low-privileged. Almost every later page in this
section depends on the output of one of these two phases.

## Purpose

- Confirm a domain controller's identity and reachable services before
  spending a credential against it.
- Enumerate users, groups, computers, shares and the password policy with
  whatever access is available.
- Identify the signals (description-field secrets, pre-auth and SPN flags)
  that feed directly into [LDAP](ldap.md) and [Roasting](roasting.md).

## Technical explanation

### Unauthenticated recon

A domain controller is identifiable by its open ports even before any
credential is tried: 88 (Kerberos), 389/636 (LDAP/LDAPS), 445 (SMB) and
3268/3269 (global catalog). An SRV DNS record for `_ldap._tcp.dc._msdcs` in
the domain's zone resolves to every DC.

Windows historically allowed an anonymous ("null") SMB session to list
shares and sometimes users; most current builds restrict this, so a null
session commonly only reveals the `SYSVOL` and `NETLOGON` shares (world
readable by design — GPO scripts and preferences live there). A **guest**
account, where enabled, has read access most anonymous sessions do not.

### Enumerating with any valid credential

Once a credential is held, standard domain-joined tools and cross-platform
tools such as [NetExec](netexec.md) (nxc) read users, groups, computers,
sessions and the password policy directly from the DC over SMB or LDAP,
without needing the host itself to be domain-joined.

The notes' table also lists `ldapsearch` against the domain's base DN and
`rpcclient`'s `enumdomusers`/`querydominfo`/`enumdomgroups` — both work the
same unauthenticated or authenticated, and both are slower and noisier than
an LDAP query built for the question being asked (see [LDAP](ldap.md)).

### What the output feeds into

- Account `description` fields are free text and are a recurring place
  administrators leave a password or hint; search them directly rather than
  reading every object.
- `userAccountControl` flags on each user (pre-authentication not required,
  account disabled) and `servicePrincipalName` values feed
  [Roasting](roasting.md) directly — see [LDAP](ldap.md) for the exact
  filters.
- **MachineAccountQuota** (default 10) is how many computer objects a
  standard domain user may add; a non-zero value matters for
  [Delegation and coercion](delegation-and-coercion.md) and
  [NetExec](netexec.md) relay scenarios that need an attacker-controlled
  computer account.

## Relevant tools

- [NetExec](tool:netexec) runs the credentialed queries below across SMB
  and LDAP in one pass and is the successor to CrackMapExec.
- [Impacket](tool:impacket)'s `GetADUsers.py` and `lookupsid.py` enumerate
  users and SIDs without a Windows host.
- [ldapsearch](tool:ldapsearch) and [ldapdomaindump](tool:ldapdomaindump)
  query and dump the directory directly; see [LDAP](ldap.md) for filters.
- [enum4linux-ng](tool:enum4linux-ng) wraps the SMB/RPC null-session checks
  below in one run.

## Safe technical references

DNS and port recon, then a null or guest SMB session:

```bash class=assessment
nslookup -type=SRV _ldap._tcp.dc._msdcs.DOMAIN DC_IP
nmap -p 88,389,445,135,3268,3269 -sV DC_IP
nxc smb DC_IP -u '' -p '' --shares
nxc smb DC_IP -u 'guest' -p '' --users --rid-brute 10000
```

Users, groups, shares, sessions and password policy with one valid
credential:

```bash class=assessment
nxc smb DC_IP -u USER -p PASS --users --groups --shares --sessions --pass-pol
```

Account descriptions, in case a password sits in one:

```bash class=assessment
nxc ldap DC_IP -u USER -p PASS -M get-desc-users
```

MachineAccountQuota — how many computer objects this account may register:

```bash class=assessment
nxc ldap DC_IP -u USER -p PASS -M maq
```

## Important parameters

| Command | Parameter | Meaning |
|---|---|---|
| `nxc smb` | `-u '' -p ''` | Null session: anonymous, no credential at all |
| `nxc smb` | `--rid-brute 10000` | Resolve SIDs by RID up to this value, for environments that block user enumeration |
| `nxc ldap` | `-M get-desc-users` | Dump every account's `description` attribute |
| `nxc ldap` | `-M maq` | Read MachineAccountQuota |

## Common mistakes

- Assuming null-session results from the source notes still apply on a
  current, patched domain controller; most now return nothing beyond
  `SYSVOL`/`NETLOGON`.
- Reading every description field manually instead of dumping and
  `grep`-ing them for likely secret patterns.
- Treating an empty result from one tool as proof the data is unavailable,
  rather than trying the LDAP equivalent in [LDAP](ldap.md).

## Detection opportunities

- A burst of SMB or LDAP queries against the DC from a single, otherwise
  quiet host is the clearest discriminator; tools like NetExec and
  BloodHound collectors generate a distinctive volume.
- Security event 4624 (Logon Type 3, network) from an unfamiliar host
  against the DC, followed immediately by directory-wide LDAP searches.
- A guest or null-session authentication attempt (event 4625 with a blank
  or `ANONYMOUS LOGON` account name) is itself worth alerting on if the
  guest account is expected to be disabled.

The relevant ATT&CK techniques are Account Discovery: Domain Account
(T1087.002), Permission Groups Discovery: Domain Groups (T1069.002) and
Remote System Discovery (T1018).

## Mitigation

- Disable the Guest account and restrict anonymous SMB/LDAP enumeration
  (`RestrictAnonymous` and related registry policy).
- Audit and clear `description` fields that contain credentials or hints;
  treat the field as public.
- Set MachineAccountQuota to 0 unless a specific, audited process needs it.
- Alert on LDAP query volume and null-session attempts, not only on
  successful authentication.
