---
title: Delegation and coercion
description: Why unconstrained, constrained and resource-based constrained delegation each let a service act as another user, how a coercion protocol forces a machine to authenticate somewhere of the attacker's choosing, and the read-only checks that find each configuration.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md §10, §17
related:
  - active-directory/acl-abuse
  - active-directory/pass-the-hash
  - active-directory/credential-access
references:
  - ms-kerberos
---

## Overview

Kerberos delegation exists so that a middle-tier service (a web application,
a file server) can act on behalf of the user who authenticated to it, when
reaching a second, back-end service on that user's behalf. Three delegation
models trade off flexibility against blast radius very differently, and
coercion techniques exist to force a machine — often a domain controller —
to authenticate to a location an attacker controls, which matters most when
combined with unconstrained delegation.

## Purpose

- Explain what each delegation model actually permits its holder to do.
- Explain how a coercion protocol forces outbound authentication, in
  concept, without reproducing a working coercion chain.
- Give read-only checks that find each delegation configuration.

## Technical explanation

### Unconstrained delegation

A computer account configured for unconstrained delegation receives and
caches a full, forwardable copy of **any** user's Kerberos ticket-granting
ticket (TGT) that authenticates to it — not a narrow, single-service
credential, but material that can impersonate that user anywhere in the
domain. This is the broadest and riskiest delegation model precisely
because the computer holding it becomes a target: capturing a cached TGT
from that one host is equivalent to compromising whichever account last
authenticated to it. A domain controller caching the TGT of a *second* DC
or a Domain Admin is the worst case, which is why unconstrained delegation
on anything other than a domain controller is treated as a serious finding.

### Constrained delegation

Constrained delegation lists the specific services (`msDS-AllowedToDelegateTo`,
found via the [LDAP](ldap.md) filter) a given account may request a ticket
*for*, on behalf of another named user — the Service-for-User (S4U)
extension. This narrows the blast radius to the listed services, but an
account with constrained delegation to a sensitive service can still
impersonate any user (including an administrator, if the protocol allows
impersonation without their consent) to that one listed service.

### Resource-based constrained delegation (RBCD)

RBCD inverts where the trust is configured: instead of the delegating
account declaring what it may reach, the **target** computer's
`msDS-AllowedToActOnBehalfOfOtherIdentity` attribute lists which accounts
may delegate *to it*. Because this attribute can be written by anyone
holding `GenericWrite` or equivalent over the target computer object (see
[ACL abuse](acl-abuse.md)), RBCD becomes reachable the moment an attacker
controls any account — including one they created themselves, given a
non-zero `MachineAccountQuota` (see [Enumeration](enumeration.md)) — that
can write to that attribute.

### Coercion

Protocols such as MS-RPRN (the "printer bug"), MS-EFSR and MS-DFSNM each
expose a remote function that, called by any authenticated account, makes
the target machine initiate an outbound authentication attempt toward an
address of the caller's choosing. On its own this is unremarkable — it is
by design. Combined with unconstrained delegation or with an
attacker-controlled listener performing NTLM relay, it becomes a way to
force a high-value machine (most often a domain controller) to authenticate
somewhere the attacker observes or relays, without ever needing that
machine's credentials directly.

## Relevant tools

- [Impacket](tool:impacket)'s `findDelegation.py` and `getST.py` enumerate
  delegation configuration and perform S4U ticket requests respectively.
- [Rubeus](tool:rubeus) performs the Windows-side equivalents, including
  monitoring for and handling cached TGTs.
- [BloodHound](tool:bloodhound) graphs all three delegation models and
  `AllowedToAct` RBCD edges directly — see
  [BloodHound and PowerView](bloodhound-and-powerview.md).

## Safe technical references

Find every computer configured for each delegation model, without
requesting anything:

```powershell class=assessment
Get-ADComputer -Filter 'TrustedForDelegation -eq $true' -Properties TrustedForDelegation
Get-ADObject -Filter 'msDS-AllowedToDelegateTo -like "*"' -Properties msDS-AllowedToDelegateTo
Get-ADComputer -Filter 'msDS-AllowedToActOnBehalfOfOtherIdentity -like "*"' -Properties msDS-AllowedToActOnBehalfOfOtherIdentity
```

Equivalent, from Linux, as a pure enumeration pass:

```bash class=assessment
impacket-findDelegation DOMAIN/USER:PASS -dc-ip DC_IP
```

Whether a listening SMB/HTTP service on the attacker's own host received an
unexpected authentication attempt (a defensive check on your own listener,
not a coercion call against anything else):

```bash class=assessment
nxc smb LISTENER_IP -u USER -p PASS --shares
```

## Important parameters

| Attribute / flag | Meaning |
|---|---|
| `TrustedForDelegation` | This computer caches a forwardable TGT from anyone who authenticates to it (unconstrained) |
| `msDS-AllowedToDelegateTo` | The specific services this account may request a ticket for, on another user's behalf |
| `msDS-AllowedToActOnBehalfOfOtherIdentity` | Which accounts may delegate *to* this computer (RBCD) |

## Common mistakes

- Enabling unconstrained delegation on a general-purpose server because a
  legacy application required it, without revisiting the setting once the
  application is replaced.
- Treating constrained delegation as inherently safe because it is
  "constrained"; the listed service still gets a usable impersonation
  ticket.
- Overlooking that a non-zero MachineAccountQuota plus writable
  `msDS-AllowedToActOnBehalfOfOtherIdentity` together let any domain user
  reach RBCD, with no prior administrative access required.

## Detection opportunities

- Event 4769 ticket requests with the "forwardable" flag set, combined with
  a TGS request for a sensitive SPN shortly after, is the S4U/constrained
  delegation signature.
- Directory Service Access auditing (event 4662) on
  `msDS-AllowedToActOnBehalfOfOtherIdentity` writes identifies RBCD
  configuration changes as they happen.
- Unexpected outbound SMB/HTTP/WebDAV authentication attempts from a
  domain controller or other high-value server are the coercion signature,
  especially toward an external or unfamiliar listener address.

The relevant ATT&CK technique is Use Alternate Authentication Material:
Pass the Ticket (T1550.003), which these tickets are typically used with.

## Mitigation

- Avoid unconstrained delegation entirely outside of domain controllers;
  migrate legacy applications that require it to constrained or
  resource-based constrained delegation.
- Put privileged accounts in the Protected Users group or mark them "account
  is sensitive and cannot be delegated", which blocks all three delegation
  models for that account regardless of server configuration.
- Patch and disable the coercion-enabling protocols (MS-RPRN print spooler
  remote management, MS-EFSR) on domain controllers where not required, and
  enable SMB signing and LDAP signing/channel binding to blunt relay-based
  coercion.
- Set MachineAccountQuota to 0 (see [Fundamentals](fundamentals.md)) to
  remove the low-privilege precondition for RBCD via a self-created
  computer account.
