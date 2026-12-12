---
title: LDAP
description: Direct LDAP filters for the conditions that matter most during a domain assessment — disabled pre-authentication, SPNs, stale passwords, delegation flags — with the source notes' invalid filter syntax corrected.
class: assessment
status: unverified
origin: privilege-escalation/active-directory-privesc.md §1.4.14
related:
  - active-directory/enumeration
  - active-directory/roasting
  - active-directory/delegation-and-coercion
references:
  - openldap-ldapsearch
  - ms-ldap-signing
---

## Overview

Everything NetExec, BloodHound and PowerView report ultimately comes from an
LDAP query against the directory. Running the filter directly is slower to
write but faster to run, works from any host with network reach to a DC,
and is the only option when a toolkit is unavailable or blocked.

## Purpose

- Give correct, runnable filters for the conditions the notes describe,
  with the attribute and operator errors found in the source fixed.
- Explain why each corrected filter was wrong, so the same mistake is not
  repeated against a different attribute.

## Technical explanation

### What the source notes got wrong

The notes' filter table has four errors, found by comparing the described
output against how AD's schema actually behaves:

- **`(objectclass*)` is not a valid filter.** A presence filter needs an
  attribute name: `(objectClass=*)` matches every object; the notes'
  shorthand simply does not parse.
- **`(ou=OU=Users,DC=...)` and `(distinguishedName=*,OU=Sales,...)` do not
  work this way.** `ou` and `distinguishedName` are not wildcard path
  attributes; LDAP has no substring match on DN syntax. To search one
  container, set the search **base** to that DN (`-b
  "OU=Sales,DC=corp,DC=local"`) and filter on ordinary attributes, not on
  the DN itself.
- **`(objectCategory=serviceAccount)` is not an AD object category.**
  Service accounts intended to be queried this way are
  **group-managed service accounts**, whose class is
  `msDS-GroupManagedServiceAccount` (or `msDS-ManagedServiceAccount` for
  the older, single-host variant) — filter on `objectClass`, not an
  invented category.
- **`(objectClass=cACertificate)` is not an object class.**
  `cACertificate` is an *attribute* that holds a CA's certificate, found on
  **certificationAuthority** and **pKIEnrollmentService** objects in the
  configuration partition — filter on those classes; see
  [Active Directory Certificate Services](adcs.md).

### Reading `userAccountControl`

Account flags that the filters below depend on are bits in the
`userAccountControl` integer, matched with LDAP's bitwise-AND extensible
match (`:1.2.840.113556.1.4.803:`): bit `2` is `ACCOUNTDISABLE`, bit
`4194304` is `DONT_REQ_PREAUTH` (the AS-REP roasting precondition).

## Relevant tools

- [ldapsearch](tool:ldapsearch) runs any filter here directly from Linux.
- [ldapdomaindump](tool:ldapdomaindump) and [BloodHound](tool:bloodhound-python)
  turn the same data into a browsable, graphable dump — see
  [BloodHound and PowerView](bloodhound-and-powerview.md) for when a full
  collection is the better tool.

## Safe technical references

Base search, correctly scoped to one OU instead of filtering on the DN:

```bash class=assessment
ldapsearch -x -H ldap://DC_IP -D 'USER@DOMAIN' -w PASS -b "OU=Sales,DC=corp,DC=local" "(objectClass=*)"
```

Accounts with Kerberos pre-authentication disabled (AS-REP roastable):

```bash class=assessment
ldapsearch -x -H ldap://DC_IP -D 'USER@DOMAIN' -w PASS -b "DC=corp,DC=local" "(userAccountControl:1.2.840.113556.1.4.803:=4194304)" sAMAccountName
```

Accounts carrying a service principal name (Kerberoastable), excluding
machine accounts and disabled accounts:

```bash class=assessment
ldapsearch -x -H ldap://DC_IP -D 'USER@DOMAIN' -w PASS -b "DC=corp,DC=local" "(&(objectCategory=person)(servicePrincipalName=*)(!(userAccountControl:1.2.840.113556.1.4.803:=2)))" sAMAccountName servicePrincipalName
```

Group-managed service accounts, which have their own password-retrieval
path (see [Managed accounts and LAPS](managed-accounts-and-laps.md)):

```bash class=assessment
ldapsearch -x -H ldap://DC_IP -D 'USER@DOMAIN' -w PASS -b "DC=corp,DC=local" "(objectClass=msDS-GroupManagedServiceAccount)" sAMAccountName
```

Accounts delegated to via `msDS-AllowedToDelegateTo` (constrained
delegation candidates — see [Delegation and coercion](delegation-and-coercion.md)):

```bash class=assessment
ldapsearch -x -H ldap://DC_IP -D 'USER@DOMAIN' -w PASS -b "DC=corp,DC=local" "(msDS-AllowedToDelegateTo=*)" sAMAccountName msDS-AllowedToDelegateTo
```

Descriptions containing a likely secret, and stale passwords:

```bash class=assessment
ldapsearch -x -H ldap://DC_IP -D 'USER@DOMAIN' -w PASS -b "DC=corp,DC=local" "(description=*pass*)" sAMAccountName description
ldapsearch -x -H ldap://DC_IP -D 'USER@DOMAIN' -w PASS -b "DC=corp,DC=local" "(&(servicePrincipalName=*)(pwdLastSet<=TIME_90_DAYS_AGO))" sAMAccountName pwdLastSet
```

Certification authorities registered in the forest's configuration
partition:

```bash class=assessment
ldapsearch -x -H ldap://DC_IP -D 'USER@DOMAIN' -w PASS -b "CN=Configuration,DC=corp,DC=local" "(objectClass=pKIEnrollmentService)" cn dNSHostName
```

## Important parameters

| Filter fragment | Meaning |
|---|---|
| `userAccountControl:1.2.840.113556.1.4.803:=4194304` | Bitwise AND against `DONT_REQ_PREAUTH` |
| `userAccountControl:1.2.840.113556.1.4.803:=2` | Bitwise AND against `ACCOUNTDISABLE` |
| `-b "OU=...,DC=...,DC=..."` | Search base — the correct way to scope to a container, not a DN filter |
| `msDS-GroupManagedServiceAccount` | Correct object class for a gMSA, not `objectCategory=serviceAccount` |
| `pKIEnrollmentService` / `certificationAuthority` | Correct classes for CA objects, not `objectClass=cACertificate` |

## Common mistakes

- Reusing `(objectclass*)` or any filter missing its attribute name — LDAP
  filter syntax has no shorthand presence operator.
- Trying to filter on `ou` or `distinguishedName` to scope a search instead
  of setting `-b`.
- Searching for `objectCategory=serviceAccount` or
  `objectClass=cACertificate`, neither of which exists in the AD schema.
- Forgetting the `:1.2.840.113556.1.4.803:` bitwise-AND syntax and trying to
  match `userAccountControl` with a plain equality filter, which only
  matches an exact integer value.

## Detection opportunities

- LDAP queries carrying the `userAccountControl` bitwise filters above,
  especially for `DONT_REQ_PREAUTH` or SPN presence, are a strong signal
  when they come from a non-administrative, non-tooling host.
- Directory Service Access auditing (event 4662) on sensitive attributes
  such as `msDS-AllowedToDelegateTo` and `servicePrincipalName` surfaces
  both the read and any later write.

## Mitigation

- Enable LDAP signing and channel binding so unauthenticated and unsigned
  queries are rejected outright.
- Audit and alert on queries using the bitwise extensible match operator
  against `userAccountControl`, which has few legitimate high-volume uses.
- Treat the corrected filters above as what defenders should also run
  periodically, to find and fix the exposed accounts before an assessor or
  attacker does.
