---
title: NetExec for Active Directory assessment
description: What NetExec actually queries across SMB, LDAP and WinRM, how to read its output responsibly, and why fleet-wide credential validation needs the same lockout caution as any other authentication attempt.
class: assessment
status: unverified
related:
  - active-directory/enumeration
  - active-directory/lateral-movement
  - active-directory/credential-access
references:
  - netexec-wiki
---

## Overview

NetExec (the actively maintained successor to CrackMapExec) is a single
tool that wraps dozens of individually scriptable SMB, LDAP, WinRM and
MSSQL operations — enumeration, credential validation, and remote
command execution — behind one consistent protocol-first command
interface. Because it is used throughout this section's other pages for
individual operations, this page documents what it is actually doing
under the hood and how to read its output, rather than repeating each
operation again.

## Purpose

- Explain NetExec's protocol-module structure and what each protocol
  flag actually queries.
- Explain how to read its success/failure/Pwn3d! output markers.
- Reiterate the lockout-policy caution that applies to any fleet-wide
  credential check, not just explicit password spraying.

## Technical explanation

NetExec is organized around one subcommand per protocol (`smb`, `ldap`,
`winrm`, `mssql`, `ssh`, `rdp` and others), each of which performs a
genuine protocol-level authentication or query — there is no separate
"NetExec protocol"; it is a thin, consistent wrapper over standard SMB
session setup, LDAP bind/search, and WinRM negotiation. Supplying
credentials to any subcommand performs a real authentication attempt
against every target host listed, which means running it against many
hosts is functionally equivalent to a credential-validation sweep and
inherits the same lockout-policy caution covered in
[Credential access](credential-access.md) — checking the domain's
lockout threshold before a multi-host run is not optional.

Its module system (`-M`) extends each protocol subcommand with specific
checks — for example an SMB module that reads local SAM/LSA secrets where
administrative access succeeds, or an LDAP module that pulls domain
trust or password-policy information — each of which is itself a
documented, named query, not an opaque black box.

Output conventions matter for correct interpretation: a green `[+]` line
means the supplied credential authenticated successfully to that host; a
`(Pwn3d!)` suffix specifically means the authenticated credential also
holds local administrative rights on that host (confirmed via a
follow-up check, not merely a successful logon) — the two are easy to
conflate when skimming output quickly across many hosts.

## Relevant tools

- [NetExec](tool:netexec) is the tool this page documents.
- [CrackMapExec](tool:crackmapexec) is the predecessor project NetExec
  forked from; some older documentation still refers to it by that name.

## Safe technical references

Validate a credential against a host list without attempting any
privileged action, confirming authentication only:

```bash class=assessment
nxc smb targets.txt -u USERNAME -p PASSWORD
```

Pull domain password policy via the LDAP module before any credential
sweep, to confirm lockout headroom:

```bash class=assessment
nxc ldap DC_IP -u USERNAME -p PASSWORD -M get-domain-info
```

Confirm which hosts a validated credential holds local administrative
rights on — this is what the `(Pwn3d!)` marker reports, made explicit
rather than inferred from color:

```bash class=assessment
nxc smb targets.txt -u USERNAME -p PASSWORD --local-auth -x "whoami"
```

## Important parameters

| Flag/output | Meaning |
|---|---|
| `-M <module>` | Loads a named, documented protocol extension; check the module's own description for exactly what it queries |
| `[+]` | Successful authentication to that host with the supplied credential |
| `(Pwn3d!)` | The authenticated credential also holds local administrator rights, confirmed separately from authentication |
| `--continue-on-success` | Keeps testing remaining hosts/credentials after a hit, relevant to lockout-risk accounting during a sweep |

## Common mistakes

- Running an unscoped credential sweep against every host in a large
  environment without first checking lockout policy, treating NetExec's
  convenience as exempting it from the caution given to explicit
  password spraying.
- Reading a plain `[+]` as administrative access, when it only confirms
  successful authentication; `(Pwn3d!)` is the separate, explicit signal
  for admin rights.
- Running a module against production infrastructure without first
  reading what that specific module actually does, since modules vary
  widely in scope from passive enumeration to active changes.

## Detection opportunities

- A single source host authenticating via SMB/LDAP/WinRM to many
  distinct targets in quick succession is NetExec's typical traffic
  pattern, regardless of which specific module is loaded.
- The SMB named pipe and session-setup pattern NetExec's default modules
  use is consistent enough to fingerprint at the network level in many
  environments; EDR and network detection rules built for "credential
  validation sweep" generally catch this tool along with its
  predecessors and alternatives.
- Correlate with the detection guidance already given on
  [Credential access](credential-access.md),
  [Pass-the-hash](pass-the-hash.md), and
  [Lateral movement](lateral-movement.md) for the specific operation a
  given NetExec run is performing.

## Mitigation

- Apply the same lockout-policy and monitoring controls described in
  [Credential access](credential-access.md); NetExec does not need a
  separate mitigation, because it exercises the same authentication
  paths those controls already cover.
- Monitor for the authentication-sweep traffic pattern described above,
  rather than trying to fingerprint this specific tool by name or
  version string.
