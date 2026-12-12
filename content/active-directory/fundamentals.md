---
title: Fundamentals
description: The object model, trust relationships and built-in privileged groups that every other Active Directory page assumes — domains, forests, the global catalog, SPNs, and read-only commands to look at all of them.
class: assessment
status: unverified
related:
  - active-directory/index
  - active-directory/enumeration
  - active-directory/ldap
  - windows-security/privileges-and-tokens
references:
  - ms-ad-trusts
  - ms-kerberos
  - attack-t1069-002
---

## Overview

Active Directory stores every user, computer, group and policy as an
**object** in a hierarchical database replicated across domain controllers
(DCs). Everything the rest of this section covers — Kerberos tickets, LDAP
queries, BloodHound's graph, ACL abuse — is a different way of reading or
changing those objects. This page is the map the other pages assume.

## Purpose

- Name the structures (domain, tree, forest, trust) so later pages can refer
  to them without re-explaining.
- Identify the object classes and attributes enumeration and LDAP queries
  target.
- List the built-in groups whose membership is itself a privilege-escalation
  target.

## Technical explanation

### Domains, trees and forests

A **domain** is one replicated database and one security boundary for group
policy and authentication. A **tree** is a set of domains sharing a
contiguous DNS namespace (`corp.local`, `eu.corp.local`); a **forest** is one
or more trees sharing a schema and configuration partition and, critically,
the **Enterprise Admins** and **Schema Admins** groups, which exist only at
the forest root and have rights across every domain in the forest. A forest,
not a domain, is usually the real security boundary — see
[Trusts](trusts.md).

### The object model

Every object has a **distinguished name** (DN, e.g.
`CN=Alice,OU=Sales,DC=corp,DC=local`), a **globally unique identifier**
(GUID, stable even if the object moves or is renamed) and a **security
identifier** (SID, which encodes the domain and a relative identifier,
RID — well-known RIDs such as 500 (built-in Administrator) and 512 (Domain
Admins) are the same in every domain). Users, computers and groups are the
objects enumeration targets most; `userAccountControl` flags (disabled,
smartcard-required, "password never expires", "don't require Kerberos
pre-auth") and `servicePrincipalName` (SPN) values on an account are
attributes that change what is possible against that one account — see
[LDAP](ldap.md) for the filters that find each condition.

### Service principal names

An SPN (`service/host:port`) registers which service a computer or user
account exposes, and is what lets Kerberos issue a ticket for that service
without the client ever handling the account's password. An SPN on a *user*
account rather than a *computer* account is the precondition for
[Kerberoasting](roasting.md), because a user account's password — unlike a
computer account's long random one — is attacker-crackable.

### The global catalog

A **global catalog** (GC) server holds a partial, read-only copy of every
object in the forest (not just its own domain), which is what lets a query
find an object anywhere in the forest without knowing which domain holds it.
GC queries use port 3268 (389 LDAP) and 3269 (636 LDAPS) instead of 389/636.

### Built-in privileged groups

- **Domain Admins** and **Enterprise Admins** — full control of the domain,
  and (Enterprise Admins only) the forest.
- **Administrators** (domain local, on every machine) and **Server
  Operators**, **Backup Operators**, **Account Operators** — each grants a
  narrower but still dangerous right (Backup Operators can read any file via
  the backup privilege; Account Operators can reset most user passwords).
- **Group Policy Creator Owners** — can create GPOs, though linking one to
  an OU still needs rights on that OU; see [Group Policy](group-policy.md).
- **Protected Users** — the opposite of a target: membership disables NTLM,
  DES/RC4 Kerberos and credential delegation for that account, closing off
  several of the techniques on later pages. See
  [Pass-the-hash](pass-the-hash.md) and
  [Credentials: Kerberos](../credentials/kerberos.md).

## Relevant tools

- [Impacket](tool:impacket)'s `lookupsid.py` and `GetADUsers.py` read object
  and SID information without Windows tools.
- [PowerView](tool:powerview) wraps most of the queries below in
  purpose-built cmdlets; see
  [BloodHound and PowerView](bloodhound-and-powerview.md).

## Safe technical references

Domain and forest metadata, from a domain-joined host:

```powershell class=assessment
Get-ADDomain
Get-ADForest
```

The same without the `ActiveDirectory` module, from any host that can reach
a DC:

```bash class=assessment
nxc ldap DC_IP -u USER -p PASS -M get-domain-info
```

An account's SID, and the well-known RID for Domain Admins (512) resolved
in that domain:

```powershell class=assessment
Get-ADUser -Identity USER -Properties SID | Select-Object SamAccountName, SID
Get-ADGroup -Identity 'Domain Admins' | Select-Object SamAccountName, SID
```

Membership of the built-in privileged groups:

```powershell class=assessment
Get-ADGroupMember -Identity 'Domain Admins'
Get-ADGroupMember -Identity 'Enterprise Admins' -Server (Get-ADForest).RootDomain
Get-ADGroupMember -Identity 'Backup Operators'
Get-ADGroupMember -Identity 'Account Operators'
```

## Important parameters

| Command | Parameter | Meaning |
|---|---|---|
| `Get-ADGroupMember` | `-Identity 'Enterprise Admins' -Server <forest root>` | Enterprise Admins exists only at the forest root domain |
| `Get-ADUser` | `-Properties userAccountControl` | Raw UAC flags; decode with [LDAP](ldap.md)'s filter table |
| `nxc ldap` | `-M get-domain-info` | Domain functional level, trusts and policy without the AD module |

## Common mistakes

- Treating Domain Admins as the only privileged group; Backup Operators,
  Account Operators and Server Operators are each a path to full compromise.
- Checking only the current domain's Enterprise Admins membership and
  missing that the group lives at the forest root.
- Assuming an SPN belongs to a service (computer) account; an SPN on a user
  account is what makes it roastable.

## Detection opportunities

- Group Policy or SIEM alerting on membership changes to the privileged
  groups above (event 4728/4732/4756 for additions to global/domain
  local/universal security groups).
- A query against the Enterprise Admins group from a workstation outside
  the forest-root domain's admin tier is unusual and worth investigating.

The relevant ATT&CK technique is Permission Groups Discovery: Domain Groups
(T1069.002).

## Mitigation

- Keep Domain Admins and Enterprise Admins membership minimal and
  time-bound (just-in-time administration); audit membership regularly.
- Tier administration so that domain-wide credentials are never entered on a
  workstation-tier host.
- Put break-glass and service accounts that must stay in a privileged group
  into the Protected Users group (see [Credentials: Kerberos](../credentials/kerberos.md))
  and review the Backup/Account/Server Operators groups with the same
  scrutiny as Domain Admins.
