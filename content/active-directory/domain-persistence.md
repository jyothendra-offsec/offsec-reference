---
title: Domain persistence
description: Why forged Kerberos tickets built from the krbtgt or a service account's key material grant durable, hard-to-revoke access, and the monitoring that detects them.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md §13
related:
  - active-directory/credential-access
  - active-directory/roasting
  - post-exploitation/persistence
references:
  - attack-t1558
  - attack-t1558-001
  - attack-t1558-002
---

## Overview

Golden and silver tickets are both forged Kerberos tickets — built offline
using key material the attacker already holds, rather than requested from
a domain controller through the normal AS/TGS exchange. They are a
post-domain-compromise persistence mechanism: both require secrets that
are only obtainable after a level of access equivalent to, or very close
to, Domain Admin, which is why they belong under persistence rather than
privilege escalation.

## Purpose

- Explain the key material each forged-ticket type requires and what it
  grants.
- Make clear why both are strictly post-compromise techniques with
  significant rules-of-engagement and cleanup implications.
- Give detection signals that do not depend on catching the forgery
  itself.

## Technical explanation

### Golden tickets

The krbtgt account's key encrypts every TGT issued by the domain. Anyone
holding that key (obtainable only via DCSync or equivalent domain-controller-level
access, see [Credential access](credential-access.md)) can construct a
TGT for any username, any group memberships, and any lifetime, entirely
offline — the forged ticket is cryptographically indistinguishable from a
genuine one to any system that only checks the krbtgt signature. Because
revocation means rotating the krbtgt key (twice, due to the two-generation
password-history requirement Kerberos relies on) and invalidates every
outstanding ticket domain-wide, a golden ticket is one of the most
disruptive compromises to remediate, not just to obtain.

### Silver tickets

A silver ticket is the same forgery technique applied to a single
service's account key rather than krbtgt — it only ever grants access to
that one service, and it bypasses the domain controller's TGS issuance
check (the KDC never sees the forged service ticket), but it cannot act as
a TGT for any other service. It requires the targeted service account's
NT hash, which is a narrower and more specific precondition than the
domain-wide krbtgt compromise a golden ticket needs.

### Other persistence mechanisms

The original source material also names DSRM password abuse, AdminSDHolder
modification, and installing a custom Security Support Provider (SSP) as
domain-persistence techniques. Each requires existing high-privilege
access to configure, and each is explicitly a post-Domain-Admin,
authorized-engagement-scope technique that must be documented and
reverted at engagement close under any reasonable rules of engagement —
they are named here for completeness, not elaborated as procedures.

## Relevant tools

- [Mimikatz](tool:mimikatz) forges both golden and silver tickets given
  the required key material.
- [Impacket](tool:impacket)'s `ticketer.py` performs the equivalent
  forgery from Linux.
- [Rubeus](tool:rubeus) can inject a forged ticket into a Windows logon
  session for use.

## Safe technical references

Audit krbtgt account age and rotation history, read-only — a krbtgt
password that has never been rotated is itself a finding, independent of
any specific compromise:

```powershell class=assessment
Get-ADUser krbtgt -Properties PasswordLastSet, pwdLastSet
```

Confirm AdminSDHolder's ACL matches the expected baseline rather than
containing unexpected entries:

```powershell class=assessment
Get-ADObject "CN=AdminSDHolder,CN=System,DC=domain,DC=local" -Properties ntSecurityDescriptor
```

Check for a non-default Security Support Provider configuration, which a
custom SSP persistence mechanism would alter:

```powershell class=defensive
Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\Lsa' -Name 'Security Packages'
```

## Important parameters

| Item | Meaning |
|---|---|
| krbtgt key | Signs every TGT in the domain; compromise enables golden tickets |
| Service account NT hash | Signs service tickets for that one service; compromise enables a silver ticket for it |
| `PasswordLastSet` on krbtgt | Age of the signing key; should be rotated on a defined schedule and immediately after any suspected compromise |

## Common mistakes

- Rotating the krbtgt password only once after a suspected golden-ticket
  compromise; Kerberos keeps the previous key valid during the transition
  window, so a single rotation does not fully invalidate forged tickets.
- Treating a silver ticket against one service as low-impact without
  checking what that specific service account is itself trusted to do.
- Leaving AdminSDHolder's ACL unreviewed; it is both a protection mechanism
  (it periodically overwrites protected-group members' ACLs) and a
  persistence target if an attacker modifies the template itself.

## Detection opportunities

- Event 4769 service ticket requests with no corresponding, correctly
  ordered event 4768 AS-REQ are a strong golden/silver-ticket indicator,
  since forged tickets skip the normal AS exchange.
- An unusually long TGT lifetime, or a ticket whose group membership
  (PAC) does not match the account's actual current group membership in
  the directory, is a golden-ticket indicator.
- Any change to AdminSDHolder's ACL, or registration of a new Security
  Support Provider, should alert immediately — both are rare, deliberate
  administrative actions under normal operation.

The relevant ATT&CK technique is Steal or Forge Kerberos Tickets (T1558),
specifically its Golden Ticket (T1558.001) and Silver Ticket (T1558.002)
sub-techniques.

## Mitigation

- Rotate the krbtgt password twice, with time between rotations, on a
  regular schedule and immediately following any suspected Domain Admin
  or DCSync-level compromise.
- Minimize the number of accounts with DCSync-capable rights (see
  [ACL abuse](acl-abuse.md)), since that permission is the actual
  precondition for golden-ticket forgery.
- Monitor AdminSDHolder and SSP registration changes with the same
  priority as Domain Admin group membership changes.
- Set a maximum Kerberos ticket lifetime consistent with organizational
  risk tolerance, bounding how long any single forged or stolen ticket
  remains useful.
