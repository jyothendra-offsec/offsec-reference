---
title: ACL abuse
description: Why GenericAll, GenericWrite, WriteDacl, WriteOwner and AddKeyCredentialLink over an AD object are each a path to compromising it, and the read-only checks that find who holds one of these rights before it is used.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md §9, §18
related:
  - active-directory/delegation-and-coercion
  - active-directory/roasting
  - active-directory/bloodhound-and-powerview
references:
  - bloodhound
---

## Overview

Every AD object carries a discretionary access control list (DACL) that
Windows evaluates the same way whether the request comes from a
Group-Policy-driven administrative tool or from an attacker who found an
over-broad grant. A permission intended for one narrow administrative task
(a help-desk password reset, a provisioning script) often grants, as a
side-effect, the ability to fully control the object — and BloodHound's ACL
edges exist precisely because this is rarely obvious from the permission's
name alone.

## Purpose

- Map each commonly abused AD permission to what it actually lets its
  holder do.
- Explain why a permission granted for one purpose often enables several
  others.
- Give read-only checks that find who currently holds each of these
  permissions.

## Technical explanation

### The permissions and what each one reaches

- **`GenericAll`** grants full control of the object: on a user, this
  includes resetting its password and reading any attribute; on a group, it
  includes adding or removing members; on a computer, it includes most of
  what is listed below for `GenericWrite`.
- **`GenericWrite`** allows writing most non-protected attributes. On a
  user or computer this is enough to add a service principal name (opening
  it to [Kerberoasting](roasting.md)) or, via
  `msDS-KeyCredentialLink`, to register an attacker-controlled certificate
  the account can then authenticate with — "Shadow Credentials". On a
  group, `GenericWrite`/`WriteProperty` over `member` is enough to add
  members.
- **`WriteDacl`** lets the holder modify the object's own DACL — including
  granting themselves `GenericAll`, which makes it equivalent in practice
  even though it looks narrower.
- **`WriteOwner`** lets the holder change the object's owner to themselves;
  an owner can then grant themselves any right via `WriteDacl`, so this is
  also equivalent to full control, just one step removed.
- **`ForceChangePassword`** permits resetting a user's password without
  knowing the current one — narrower than `GenericAll`, but sufficient on
  its own to take over the account.
- **`AddKeyCredentialLink` / `msDS-KeyCredentialLink` write access** is the
  specific right Shadow Credentials relies on: whoever can write this
  attribute can register a certificate as an alternate authentication
  credential for the target account, then authenticate as it.
- **`DS-Replication-Get-Changes` and `-All`**, granted at the domain object
  rather than on an individual account, together grant the ability to
  request directory replication — what [Credential access](credential-access.md)
  covers as DCSync. A `WriteDacl` or `GenericAll` holder on the domain
  object can grant these rights to themselves.

### Why one grant becomes several

Because `WriteDacl` and `WriteOwner` both lead back to `GenericAll` through
one extra step, and `GenericAll` subsumes every narrower permission, the
practical question BloodHound's path-finding answers is not "does this
account have *a* permission" but "does any chain of these permissions reach
a privileged object" — which is why a seemingly minor grant three hops away
from Domain Admins is still worth fixing.

## Relevant tools

- [BloodHound](tool:bloodhound) graphs every ACE above as a distinct edge
  type and finds the shortest chain to a privileged object — see
  [BloodHound and PowerView](bloodhound-and-powerview.md).
- [PowerView](tool:powerview)'s `Get-DomainObjectAcl` and
  `Find-InterestingDomainAcl` read the same permissions one object at a
  time.

## Safe technical references

Find every interesting (non-default, potentially abusable) ACE domain-wide:

```powershell class=assessment
Find-InterestingDomainAcl -ResolveGUIDs
```

Permissions on one specific object, and who holds them:

```powershell class=assessment
Get-DomainObjectAcl -Identity TARGET_OBJECT -ResolveGUIDs |
  Where-Object { $_.ActiveDirectoryRights -match 'GenericAll|GenericWrite|WriteDacl|WriteOwner' }
```

Who holds `AddKeyCredentialLink` rights (the Shadow Credentials
precondition) on user and computer objects:

```powershell class=assessment
Get-DomainObjectAcl -ResolveGUIDs | Where-Object ObjectAceType -eq 'ms-DS-Key-Credential-Link'
```

Who holds replication rights on the domain object (the DCSync
precondition):

```powershell class=assessment
Get-DomainObjectAcl -Identity "DC=corp,DC=local" -ResolveGUIDs |
  Where-Object ObjectAceType -match 'DS-Replication-Get-Changes'
```

## Important parameters

| Permission | Typical practical effect |
|---|---|
| `GenericAll` | Full control: password reset, group membership, any attribute |
| `GenericWrite` | Most attributes, including SPN and `msDS-KeyCredentialLink` |
| `WriteDacl` / `WriteOwner` | One step from `GenericAll`, via rewriting the ACL or ownership |
| `ForceChangePassword` | Password reset only, no other attribute access |
| `DS-Replication-Get-Changes(-All)` on the domain object | DCSync (see [Credential access](credential-access.md)) |

## Common mistakes

- Dismissing `WriteDacl` or `WriteOwner` as lower-risk than `GenericAll`
  because the name sounds narrower; both reach it in one additional step.
- Checking individual object permissions by hand instead of running a
  graph search, which misses multi-hop chains to a privileged object.
- Granting `GenericWrite` or broader for a single provisioning need instead
  of the one specific attribute that task requires.

## Detection opportunities

- Directory Service Access auditing (event 4662) on the properties above,
  especially `msDS-KeyCredentialLink` and the replication control access
  rights, which have few legitimate high-volume uses.
- A DACL or ownership change on a privileged object (events 4670/5136)
  outside of a known administrative change window.
- A password reset (event 4724) performed by a principal other than a
  help-desk or self-service tool account.

## Mitigation

- Run the queries above defensively and on a schedule, not only during an
  authorised assessment; fixing an over-broad grant closes every technique
  that chains through it.
- Grant the narrowest permission that satisfies a provisioning need
  (`ForceChangePassword` rather than `GenericAll` for a password-reset
  tool, for example) and avoid delegating at the OU level where a
  per-object grant would do.
- Audit `WriteDacl`/`WriteOwner` with the same scrutiny as `GenericAll`;
  both reach full control.
