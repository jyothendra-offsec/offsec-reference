---
title: Credential access in Active Directory
description: Password spraying, local secret dumping and DCSync in concept — what each technique actually reads, the lockout and permission preconditions that gate it, and how to detect it, without reproducing runnable attack commands.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md §4, §9, §16
related:
  - active-directory/acl-abuse
  - active-directory/roasting
  - active-directory/managed-accounts-and-laps
  - credentials/windows-credential-stores
references:
  - attack-t1003
  - attack-t1003-006
---

## Overview

"Credential access" in an Active Directory context covers three distinct
mechanisms with different preconditions: guessing passwords against the
domain's own authentication service, reading secrets already cached on a
compromised host, and replicating secrets directly from a domain
controller. Each has a narrow, well-defined precondition and a
correspondingly specific detection signal.

## Purpose

- Explain what password spraying actually tests, and why lockout policy
  must be checked first.
- Explain what local secret dumping reads, and why it requires existing
  administrative access to that host.
- Explain the DCSync precondition and why it is an ACL-abuse issue, not a
  separate vulnerability.

## Technical explanation

### Password spraying

Password spraying tries one or a small number of candidate passwords
against many accounts, rather than many passwords against one account,
specifically to stay under each account's individual lockout threshold.
It only works where organizational password policy allows a predictable
or commonly-reused password, and it is detectable the moment a lockout
policy is actually enforced and monitored — which is why checking the
domain's lockout policy is the mandatory first step, not an optional
courtesy.

### Local secret dumping

Windows caches credential material in several places once a user has
authenticated: the SAM database (local account hashes), LSA secrets
(service account passwords, cached DC trust), and the LSASS process
memory (plaintext or hash material for interactively logged-on users).
Reading any of these requires the dumping tool to already run with local
administrator or SYSTEM privileges on that host — this is a
post-compromise technique for harvesting more credentials from a host
already owned, not a privilege-escalation technique against that host
itself. See [Windows credential stores](../credentials/windows-credential-stores.md)
for the full mechanism.

### DCSync

The Directory Replication Service (DRS) protocol lets a domain controller
ask another domain controller to replicate changes, which necessarily
includes password hashes. Any principal holding the
`DS-Replication-Get-Changes` and `DS-Replication-Get-Changes-All`
extended rights on the domain object can issue this same replication
request *as if it were a domain controller*, without ever touching an
actual DC's disk or memory. This is not a flaw in the replication
protocol — it is a permission that is supposed to be held only by domain
controllers and a small number of built-in groups, so DCSync capability is
precisely as dangerous as the ACL misconfiguration that grants those
rights to anyone else (see [ACL abuse](acl-abuse.md)).

## Relevant tools

- [Impacket](tool:impacket)'s `secretsdump.py` performs all three of local
  SAM/LSA extraction (against a host, given admin credentials), remote
  registry-based dumping, and DCSync (given replication rights).
- [NetExec](tool:netexec) wraps the equivalent remote SAM/LSA/DPAPI
  extraction for fleet-wide credential auditing.
- [Mimikatz](tool:mimikatz) performs LSASS-memory extraction on the local
  host it runs on.
- [Kerbrute](tool:kerbrute) performs pre-authentication password sprays
  without a full Kerberos AS exchange, reducing lockout risk during
  authorized testing.

## Safe technical references

Check lockout policy before any spray is attempted — this is the single
most important safety gate for this technique:

```powershell class=assessment
Get-ADDefaultDomainPasswordPolicy
```

Audit who currently holds DCSync-capable replication rights, read-only:

```powershell class=assessment
Get-ADObject "DC=domain,DC=local" -Properties ntSecurityDescriptor |
  Select-Object -ExpandProperty ntSecurityDescriptor |
  Select-Object -ExpandProperty Access |
  Where-Object { $_.ObjectType -match '1131f6ad|1131f6aa' }
```

Audit local account and LSA secret exposure defensively, by confirming
Credential Guard / LSA protection is enabled rather than by dumping
anything:

```powershell class=defensive
Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\Lsa' -Name RunAsPPL
```

## Important parameters

| Item | Meaning |
|---|---|
| Lockout threshold | How many failed attempts trigger a lockout; must stay above the spray's attempt count |
| `DS-Replication-Get-Changes` | Right to replicate non-secret changes |
| `DS-Replication-Get-Changes-All` | Right to replicate secret attributes (password hashes); the actual DCSync precondition |
| `RunAsPPL` | Whether LSA runs as a protected process, blocking ordinary LSASS memory reads |

## Common mistakes

- Spraying without first checking lockout policy, risking a self-inflicted
  denial of service against the organization's own users.
- Treating LSASS/SAM dumping as a privilege-escalation technique, when it
  requires administrative access as a precondition rather than granting it.
- Granting `DS-Replication-Get-Changes-All` broadly (sometimes done
  accidentally via a delegated-administration ACL template) without
  recognizing it as equivalent to Domain Admin for credential purposes.

## Detection opportunities

- A burst of event 4625 (failed logon) across many distinct accounts from
  one source in a short window is the password-spray signature.
- Event 4662 showing a non-DC principal reading
  `DS-Replication-Get-Changes-All` on the domain object, or network
  replication traffic (MS-DRSR) from a host that is not a domain
  controller, is the DCSync signature.
- EDR/Sysmon alerts on LSASS process access from a non-standard process
  (access mask including `PROCESS_VM_READ`) catch local memory dumping.

Relevant ATT&CK techniques: OS Credential Dumping (T1003) and its DCSync
sub-technique (T1003.006).

## Mitigation

- Enforce a strong password policy and monitor for spray patterns rather
  than relying on lockout alone, since an attacker can tune attempt count
  to stay under threshold.
- Enable Credential Guard and LSA protection (`RunAsPPL`) to block
  in-memory LSASS reads on supported Windows versions.
- Restrict `DS-Replication-Get-Changes-All` to domain controllers and the
  built-in groups that require it; audit this specific permission
  whenever reviewing delegated AD administration.
