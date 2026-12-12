---
title: Active Directory Certificate Services (ADCS)
description: How misconfigured certificate templates and enrollment endpoints let a certificate substitute for a password, the ESC1-style misconfiguration classes PKI auditing tools flag, and the detection and hardening that close them.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md §14
related:
  - active-directory/acl-abuse
  - active-directory/delegation-and-coercion
  - active-directory/pass-the-hash
references:
  - ms-adcs
  - certified-pre-owned
  - attack-t1649
---

## Overview

Active Directory Certificate Services issues X.509 certificates that can
authenticate to AD exactly as a password or Kerberos ticket would
(PKINIT). Because a certificate is a durable, offline-usable credential
once issued, a misconfigured certificate template or enrollment endpoint
is functionally equivalent to an account takeover primitive, and the
"Certified Pre-Owned" research that catalogued these issues (ESC1 through
ESC16 in various enumerations) remains the standard reference for the
whole class.

## Purpose

- Explain why certificate-based authentication is a credential-theft
  surface, not just a PKI operations concern.
- Describe the common misconfiguration shapes (as concepts, not as
  step-by-step exploitation) that PKI auditing tools flag.
- Give read-only auditing commands and mitigations for each.

## Technical explanation

### Why a certificate template can grant impersonation

A certificate template defines what the certificate it issues may be used
for and who may enroll for it. The misconfiguration family generally
referred to as ESC1 arises when a template simultaneously (a) allows a
low-privileged principal to enroll, (b) permits client authentication
usage, and (c) lets the requester supply an arbitrary Subject Alternative
Name — meaning the requester can ask for a certificate that authenticates
*as any other account*, including Domain Admin, while only holding
low-privilege enrollment rights. Related misconfiguration shapes include
templates with dangerously weak issuance requirements (no manager
approval, no authorized-signature requirement) and enrollment agent
templates that let one certificate issue certificates on behalf of other
users.

### Relaying to a CA's web enrollment endpoint

A separate issue class (commonly labeled ESC8) arises when a CA's web
enrollment interface accepts NTLM authentication over HTTP without
protections like channel binding. In that case, a coerced or relayed NTLM
authentication (see [Delegation and coercion](delegation-and-coercion.md))
can be redirected to the CA's enrollment endpoint, letting the relaying
party obtain a certificate as the coerced identity without ever knowing
its password.

### Why this is cataloged rather than walked through

Because the specific ESC numbering, template names and exploitation
sequencing change as new variants are discovered, and because a working
exploitation sequence here would be directly reusable as an attack
script, this page documents the concept and detection/mitigation and
defers to PKI-auditing-tool output (which flags the specific template and
ESC classification by name) for a given environment's actual findings.

## Relevant tools

- [Certipy](tool:certipy) performs read-only discovery of vulnerable
  certificate templates and CA configuration, and names the specific
  ESC classification each finding matches.
- [PowerView](tool:powerview) can enumerate certificate template objects
  and their ACLs directly from LDAP for manual review.

## Safe technical references

Enumerate certificate templates and CA configuration, read-only:

```bash class=assessment
certipy find -u USER@DOMAIN -p PASSWORD -dc-ip DC_IP -vulnerable
```

List certificate templates with their enrollment permissions directly
from LDAP, for a manual cross-check:

```powershell class=assessment
Get-ADObject -SearchBase "CN=Certificate Templates,CN=Public Key Services,CN=Services,CN=Configuration,DC=domain,DC=local" -Filter * -Properties *
```

Confirm whether the CA's web enrollment endpoint has NTLM relay
protections (Extended Protection for Authentication) enabled:

```powershell class=defensive
Get-WebConfigurationProperty -Filter "system.webServer/security/authentication/windowsAuthentication" -Name extendedProtection -PSPath "IIS:\Sites\Default Web Site\CertSrv"
```

## Important parameters

| Setting | Meaning |
|---|---|
| `ENROLLEE_SUPPLIES_SUBJECT` | Template flag allowing the requester to set their own SAN; the core ESC1 precondition |
| Client Authentication EKU | Marks a certificate usable for AD logon via PKINIT |
| Manager approval / authorized signatures | Issuance controls that, when absent, remove the last check on who can obtain a given template |
| Extended Protection for Authentication | CA web enrollment setting that blocks NTLM relay to the endpoint |

## Common mistakes

- Treating ADCS as out of scope for AD security review because it is
  "just PKI infrastructure" rather than an authentication mechanism in
  its own right.
- Fixing one flagged template without re-running discovery, missing
  other templates with the same misconfiguration pattern.
- Leaving a CA's web enrollment endpoint reachable over plain HTTP with
  NTLM enabled and no Extended Protection.

## Detection opportunities

- Certificate issuance events (event 4886/4887 on the CA) for a template
  that should rarely be used, or for a Subject Name that does not match
  the requesting account's own UPN, are the core ESC1-abuse signal.
- Monitor for certificate authentication (event 4768 with certificate-based
  pre-authentication) from an account that does not normally use
  certificate logon.
- CA web server logs showing NTLM authentication without Extended
  Protection headers indicate relay exposure, independent of whether
  relay has actually occurred.

The relevant ATT&CK technique is Steal or Forge Authentication Certificates
(T1649).

## Mitigation

- Remove `ENROLLEE_SUPPLIES_SUBJECT` from any template reachable by
  low-privileged enrollers, or restrict enrollment on that template to
  admins only.
- Require manager approval or authorized signatures on any template that
  grants a sensitive EKU.
- Enable Extended Protection for Authentication on CA web enrollment and
  disable HTTP enrollment where HTTPS is available.
- Re-run certificate-template discovery after any template change, as
  part of routine AD configuration review, not only after an incident.
