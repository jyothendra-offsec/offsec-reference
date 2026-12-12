---
title: BloodHound and PowerView
description: Collecting the attack-path graph with SharpHound or bloodhound-python, reading it with the BloodHound GUI, and the PowerView cmdlets that answer the same questions one object at a time.
class: assessment
status: unverified
origin: privilege-escalation/active-directory-privesc.md intro
related:
  - active-directory/index
  - active-directory/enumeration
  - active-directory/acl-abuse
  - active-directory/roasting
references:
  - bloodhound
  - bloodhound-docs
  - repo-powerview
---

## Overview

Manual enumeration answers "what is this one object?" BloodHound answers
"what is the shortest path from where I stand to Domain Admin?" by
collecting the domain's users, groups, computers, sessions and ACLs into a
graph database and querying it. PowerView answers the same questions
interactively, one object or relationship at a time, and is what to reach
for when BloodHound is unavailable or a single targeted check is faster than
a full collection.

## Purpose

- Collect a domain's objects and relationships into BloodHound without
  changing anything.
- Read the standard built-in queries that find escalation paths.
- Run the PowerView equivalents when only a Windows host, not a full
  collector run, is available.

## Technical explanation

### What a collection actually gathers

SharpHound (run from a domain-joined Windows host) and `bloodhound-python`
(run from Linux with a valid credential) both query LDAP and, for session
data, SMB and WMI/RPC on reachable hosts — the same queries
[Enumeration](enumeration.md) covers, run exhaustively and in one pass.
Session and local-admin data additionally require that the collecting
account can reach each computer, which is why a collection run from a
low-privileged account often returns a smaller graph than one run as a
domain admin for defensive review.

### Reading the graph

After import, the built-in queries most relevant to this section are
"Shortest Paths to Domain Admins", "Find Computers where Domain Users are
Local Admin", "Find all Domain Admins" and "Shortest Paths from Owned
Objects" (after marking a compromised account as **Owned**). Each edge in
the resulting path corresponds to a specific abuse technique covered
elsewhere in this section — `CanRDP` and `AdminTo` are lateral-movement
edges (see [Lateral movement](lateral-movement.md)), `GenericAll`,
`WriteDacl` and `ForceChangePassword` are [ACL abuse](acl-abuse.md),
`AllowedToDelegate` is [Delegation and coercion](delegation-and-coercion.md),
and `HasSession` combined with a crackable credential leads to
[Pass-the-hash](pass-the-hash.md).

### PowerView as the single-object tool

PowerView wraps the same LDAP queries in purpose-built cmdlets:
`Get-DomainUser`, `Get-DomainComputer`, `Get-DomainGroupMember`,
`Get-DomainObjectAcl` and `Find-InterestingDomainAcl`. It needs no prior
collection step, which makes it the faster choice for one specific
question, at the cost of not showing the graph as a whole the way
BloodHound does.

## Relevant tools

- [BloodHound](tool:bloodhound) is the graph database and GUI the
  collected data is queried through.
- [BloodHound-python](tool:bloodhound-python) collects from Linux with a
  valid credential; SharpHound (the Windows collector) is distributed with
  BloodHound itself.
- [PowerView](tool:powerview) runs the equivalent single-object queries
  interactively from a Windows host.

## Safe technical references

Collection from Linux, then from a domain-joined Windows host:

```bash class=assessment
bloodhound-python -u USER -p PASS -d DOMAIN -ns DC_IP -c All --zip
```

```powershell class=assessment
.\SharpHound.exe -c All
```

Collecting over LDAP in the same pass as other enumeration, via NetExec:

```bash class=assessment
nxc ldap DC_IP -u USER -p PASS --bloodhound -c all --dns-server DC_IP
```

PowerView equivalents for a single targeted question, without a full
collection:

```powershell class=assessment
Get-DomainUser -SPN | Select-Object samaccountname
Get-DomainComputer | Select-Object name, operatingsystem
Get-DomainGroupMember -Identity "Domain Admins"
Find-InterestingDomainAcl -ResolveGUIDs
Get-DomainObjectAcl -Identity USER -ResolveGUIDs
```

## Important parameters

| Command | Parameter | Meaning |
|---|---|---|
| `bloodhound-python` / `SharpHound.exe` | `-c All` | Collect every data type (users, groups, sessions, ACLs, trusts); narrower flags collect less and are quieter |
| `Get-DomainUser` | `-SPN` | List only accounts carrying a service principal name (Kerberoastable candidates) |
| `Find-InterestingDomainAcl` | `-ResolveGUIDs` | Resolve the raw rights GUIDs in each ACE to a readable permission name |

## Common mistakes

- Running a full `-c All` collection when only sessions or only ACLs are
  needed, generating avoidable noise across every reachable host.
- Reading BloodHound's edges as already-executed facts rather than as
  potential paths that still require the specific technique on the page the
  edge points to.
- Expecting a low-privileged collection account to see the same session and
  local-admin data an administrative account would; a thin graph can mean
  "nothing found" or "this account could not reach enough hosts to find
  it".

## Detection opportunities

- SharpHound and `bloodhound-python` generate a very high volume of LDAP
  queries and, for session collection, SMB/WMI/RPC connections to most
  domain-joined computers in a short window — a strong, well-documented
  signature.
- Security event 4624 (Logon Type 3) from one host against a large number
  of other computers in quick succession is the session-collection
  footprint specifically.
- PowerView's cmdlets run as ordinary PowerShell and are visible in
  script-block logging (event 4104) by cmdlet name.

## Mitigation

- Alert on LDAP query volume and on SMB/RPC/WMI connection fan-out from a
  single host across many domain-joined computers in a short period.
- Enable PowerShell script block logging and alert on PowerView's
  distinctive cmdlet names.
- Review the same BloodHound queries defensively on a schedule — fixing the
  edges an attacker would use is more durable than detecting the collection
  that finds them.
