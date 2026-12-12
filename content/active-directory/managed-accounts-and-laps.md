---
title: Managed accounts and LAPS
description: What group-managed service accounts and LAPS actually protect against, which permission lets an account read a password either system is holding, and the read-only checks that find who currently holds that permission.
class: sensitive
status: unverified
related:
  - active-directory/roasting
  - active-directory/credential-access
  - windows-security/privileges-and-tokens
references:
  - ms-laps
---

## Overview

Group-managed service accounts (gMSA) and Local Administrator Password
Solution (LAPS) solve the same underlying problem — a password that must
exist somewhere but should never be a static, human-chosen, long-lived
secret — by having Active Directory generate and rotate it automatically.
Both systems still store that generated password somewhere readable, and
the whole of their security rests on who is permitted to read it.

## Purpose

- Explain what each system actually protects against, and what it does not.
- Identify the specific attribute and permission that gates read access to
  the stored password in each case.
- Give read-only checks that find who currently holds that permission.

## Technical explanation

### Group-managed service accounts

A gMSA's password is a long, random value generated and rotated
automatically by a domain controller (by default every 30 days) and never
known to, or settable by, any person. It replaces the older pattern of a
human-chosen service-account password that outlives the person who set it.
The password is readable, in encrypted form, by any principal listed in the
gMSA's `msDS-GroupMSAMembership` (or, on the older single-host
`msDS-ManagedServiceAccount`, implicitly only the one host it is bound to)
— normally the specific computer accounts the service runs on. Read access
to that attribute, held by any other principal, is equivalent to holding
the service account's password.

### LAPS

LAPS randomises and rotates each computer's **local** Administrator
password and stores it, encrypted (Windows LAPS) or in clear text in a
confidential attribute (legacy LAPS), on that computer's AD object. The
attribute is `msLAPS-Password` (Windows LAPS) or `ms-Mcs-AdmPwd` (legacy).
Read access to the attribute is controlled by an explicit ACE on each
computer object — commonly granted to a help-desk or tier-2 admin group.
Any principal with that read permission, or with a misconfigured broader
permission such as `GenericAll` on the computer object, can read the
current local Administrator password.

### What each protects against, and what it does not

Both remove the "one password reused everywhere" problem that made a
single cracked or leaked credential a path to every host in scope (classic
pass-the-hash territory — see [Pass-the-hash](pass-the-hash.md)). Neither
protects against a principal that is *supposed* to have read access using
it beyond its intended purpose, nor against an over-broad permission grant
that was never audited. A LAPS or gMSA password read by an authorised
account is not a bypass; it is the system doing exactly what it is
configured to let that account do — which is why permission auditing, not
the mechanism itself, is where the exposure usually sits.

## Relevant tools

- [PowerView](tool:powerview)'s `Get-DomainObjectAcl` and `Get-DomainComputer`
  (with the LAPS attribute requested) read both the stored password, where
  permitted, and who else holds that permission.
- [BloodHound](tool:bloodhound) graphs `ReadLAPSPassword` and
  `ReadGMSAPassword` as first-class edges — see
  [BloodHound and PowerView](bloodhound-and-powerview.md).

## Safe technical references

Who can read a gMSA's password — the principals listed in its membership
attribute:

```powershell class=assessment
Get-ADServiceAccount -Identity GMSA_NAME -Properties PrincipalsAllowedToRetrieveManagedPassword |
  Select-Object Name, PrincipalsAllowedToRetrieveManagedPassword
```

Who can read LAPS passwords, domain-wide — the ACE search, not a password
read:

```powershell class=assessment
Get-ADComputer -Filter * -Properties ms-Mcs-AdmPwdExpirationTime, nTSecurityDescriptor |
  ForEach-Object { $_.nTSecurityDescriptor.Access } |
  Where-Object { $_.ObjectType -eq (Get-ADObject -SearchBase (Get-ADRootDSE).schemaNamingContext -Filter "name -eq 'ms-Mcs-AdmPwd'").schemaIDGUID }
```

Whether LAPS is deployed at all, and which policy version:

```powershell class=assessment
Get-ADObject -Filter 'objectClass -eq "msLAPS-Password"' -Properties *
Get-ADComputer -Filter * -Properties msLAPS-PasswordExpirationTime | Where-Object 'msLAPS-PasswordExpirationTime'
```

## Important parameters

| Attribute | Meaning |
|---|---|
| `PrincipalsAllowedToRetrieveManagedPassword` | Who may read a gMSA's password |
| `msLAPS-Password` | Windows LAPS encrypted password attribute |
| `ms-Mcs-AdmPwd` | Legacy LAPS clear-text password attribute |

## Common mistakes

- Treating gMSA or LAPS deployment itself as sufficient without auditing
  who actually holds read access to the stored password.
- Leaving legacy LAPS (`ms-Mcs-AdmPwd`, clear-text attribute) deployed
  alongside or instead of Windows LAPS without reviewing read ACEs.
- Granting read access at an OU level "for convenience" rather than
  per-tier, which silently widens exposure as computers move between OUs.

## Detection opportunities

- Directory Service Access auditing (event 4662) on
  `PrincipalsAllowedToRetrieveManagedPassword`, `msLAPS-Password` and
  `ms-Mcs-AdmPwd` attribute reads identifies exactly who retrieved a
  password and when.
- A read of these attributes by a principal outside the expected
  help-desk/tier group, or at an unusual volume (many computers in a short
  window), is the clearest signal of abuse.

## Mitigation

- Audit `PrincipalsAllowedToRetrieveManagedPassword` and LAPS read ACEs
  regularly; remove broad or OU-inherited grants in favour of explicit,
  per-tier delegation.
- Migrate from legacy LAPS to Windows LAPS, which encrypts the stored
  password and supports more granular access control.
- Enable auditing on the password attributes above and alert on reads
  outside the expected principal set.
