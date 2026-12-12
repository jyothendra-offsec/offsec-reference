---
title: Group Policy abuse
description: How Group Policy applies settings to an OU full of computers at once, which permissions on a GPO or its link let an account change what it pushes, and the read-only checks that find a modifiable GPO before it is abused.
class: sensitive
status: unverified
related:
  - active-directory/fundamentals
  - active-directory/acl-abuse
  - windows-security/registry-and-scheduled-tasks
references:
  - ms-gpo-security-filtering
  - attack-t1484-001
---

## Overview

A Group Policy Object (GPO) is a bundle of settings — registry values,
scheduled tasks, startup scripts, software installs — applied to every
computer or user in the organisational units (OUs) it is linked to, the
next time Group Policy refreshes (by default every 90–120 minutes, or at
startup/logon). That automatic, unattended application is exactly what
makes a modifiable GPO dangerous: a change pushed once reaches every linked
computer without further interaction.

## Purpose

- Explain which permissions, on the GPO object or on its link, actually
  grant the ability to change what a GPO pushes.
- Describe the abuse mechanism in concept, not as a ready-to-run payload.
- Give read-only checks that find a GPO an account can modify, or whose
  security filtering is unusually broad.

## Technical explanation

### Who can change a GPO

Two separate permission sets matter. **Edit rights on the GPO itself**
(`WriteProperty`/`GenericWrite`/`GenericAll` over the GPO object) let the
holder change its contents directly. **Link rights on the OU**
(`GpLink`/`GpOptions` write access) let the holder link an *existing* GPO —
including one they control — to a new OU, extending its reach without
touching the original GPO at all. Either path reaches every computer or
user the resulting link applies to, which is why both must be checked, not
just GPO-object permissions alone. The built-in **Group Policy Creator
Owners** group can create new GPOs but still needs link rights on a target
OU to deploy one anywhere.

### Security filtering and WMI filters

**Security filtering** restricts which security principals within the
linked OU actually apply a GPO (it is applied to the OU, but filtered to a
subset of its members) — a GPO with "Authenticated Users" read+apply
permission applies to everyone in scope, which is the default and usually
appropriate; a filter narrowed to a specific group is more often a sign of a
sensitive deployment (software install, credential-bearing script) worth
checking who else could still write to the GPO. A **WMI filter** further
restricts application by a query against the target machine (OS version,
hardware) and is informational, not a security boundary.

### Why this reaches so far, so fast

Because Group Policy refresh is automatic and unattended, a change to a
GPO's scheduled-task or startup-script settings executes on every linked
computer within one refresh cycle, with no interaction from any user on
those machines — the same property that makes GPO a convenient
administration tool makes a captured GPO a wide, low-interaction foothold.
This is a security-control bypass and persistence mechanism; see the
[content policy](../content-policy.md#sensitive) for why the mechanism is
described here in concept rather than as commands.

## Relevant tools

- [PowerView](tool:powerview)'s `Get-DomainGPO`, `Get-DomainOU` and
  `Get-DomainObjectAcl` enumerate GPOs, their links and their permissions.
- [BloodHound](tool:bloodhound) graphs GPO-to-OU links and the accounts
  with edit or link rights as `GPLink` and GPO-control edges — see
  [BloodHound and PowerView](bloodhound-and-powerview.md).

## Safe technical references

List GPOs and the OUs they are linked to:

```powershell class=assessment
Get-GPO -All | Select-Object DisplayName, Id
Get-ADOrganizationalUnit -Filter * -Properties gPLink | Where-Object { $_.gPLink } | Select-Object DistinguishedName, gPLink
```

Permissions on one GPO, resolved to readable rights:

```powershell class=assessment
Get-GPPermission -Guid <GPO-GUID> -All
```

Security filtering — which principals a GPO actually applies to, not just
where it is linked:

```powershell class=assessment
(Get-GPO -Guid <GPO-GUID>).GetSecurityInfo() | Where-Object Permission -eq 'GpoApply'
```

Write-level access on any GPO object or OU, domain-wide — the direct
abuse-path finder:

```powershell class=assessment
Get-ADObject -Filter 'objectClass -eq "groupPolicyContainer" -or objectClass -eq "organizationalUnit"' -Properties nTSecurityDescriptor |
  ForEach-Object { $_.nTSecurityDescriptor.Access } |
  Where-Object { $_.ActiveDirectoryRights -match 'GenericAll|GenericWrite|WriteDacl' }
```

## Important parameters

| Command | Parameter | Meaning |
|---|---|---|
| `Get-GPPermission` | `-All` | Every principal's permission on this one GPO |
| `gPLink` attribute | (on an OU) | Which GPOs apply to this OU, in precedence order |
| security filtering | "Apply Group Policy" ACE | Who the GPO actually applies to, distinct from who can edit it |

## Common mistakes

- Checking only who can edit a GPO and missing who can *link* an existing,
  already-controlled GPO to a new OU.
- Treating a WMI filter as a security control; it restricts applicability,
  not who may modify the policy.
- Assuming a GPO linked to a low-value OU is low-risk without checking
  whether it is also linked elsewhere.

## Detection opportunities

- Group Policy object changes are logged under event 5136 (directory
  service object modified) for the GPO's container, and GPO link changes
  under 5136 for the OU's `gPLink` attribute.
- A new scheduled task, startup script or registry value appearing in an
  existing GPO is a strong signal independent of who made the change;
  version-control or snapshot comparison of GPO content catches this.
- A sudden burst of identical process creation or scheduled task execution
  across many computers in the same OU, shortly after a policy refresh
  interval, indicates a GPO push rather than per-host compromise.

The relevant ATT&CK technique is Domain or Tenant Policy Modification:
Group Policy Modification (T1484.001).

## Mitigation

- Restrict GPO edit and OU link rights to a small, audited administrative
  tier; avoid delegating "Group Policy Creator Owners" broadly.
- Alert on and review every change to GPO content (event 5136) and to
  `gPLink` on sensitive OUs, ideally with before/after content diffing.
- Apply the principle of least privilege to security filtering as well as
  to edit rights — a GPO scoped only to the principals that need it limits
  blast radius even if its permissions are later found to be too broad.
