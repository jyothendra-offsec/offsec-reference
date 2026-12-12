---
title: Pass-the-hash and pass-the-ticket
description: Why NTLM and Kerberos both let a cached credential substitute for a plaintext password, how overpass-the-hash and S4U ticket reuse extend that into Kerberos, and the detection signals each leaves.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md §9, §12
related:
  - active-directory/credential-access
  - active-directory/delegation-and-coercion
  - credentials/ntlm
  - credentials/kerberos
references:
  - attack-t1550-002
  - attack-t1550-003
---

## Overview

Both NTLM and Kerberos were designed around proving knowledge of a secret
derivative — a password hash, or key material derived from one — rather
than the plaintext password itself. That design choice is also its own
weakness: once an attacker already holds the derivative (from a prior
credential-access step, see [Credential access](credential-access.md)),
the plaintext is never needed again to authenticate as that account.

## Purpose

- Explain why NTLM hashes substitute for passwords (pass-the-hash).
- Explain overpass-the-hash, which converts an NTLM hash into a full
  Kerberos ticket.
- Explain pass-the-ticket and S4U-based ticket reuse.
- Give detection signals specific to each.

## Technical explanation

### Pass-the-hash (NTLM)

The NTLM authentication exchange only ever proves the client knows the
NTLM hash of the password — it never transmits or needs the plaintext.
Any tool that holds an account's NTLM hash (obtained via a prior
credential-dumping step) can therefore authenticate as that account to
any NTLM-accepting service, with no password recovery step required.

### Overpass-the-hash

Kerberos pre-authentication (`AS-REQ`) encrypts a timestamp using a key
derived from the account's password — which, for RC4-etype Kerberos, is
the exact same NTLM hash used for pass-the-hash. Holding the NTLM hash is
therefore also sufficient to request a legitimate Kerberos TGT for that
account ("overpass-the-hash" — converting an NTLM-hash-level credential
into a full Kerberos ticket), after which Kerberos is used normally. This
matters because some services require Kerberos and reject NTLM outright,
making overpass-the-hash the bridge between an NTLM-level credential and a
Kerberos-only target.

### Pass-the-ticket and S4U reuse

A Kerberos ticket (TGT or service ticket) is itself the bearer credential
— whoever presents a valid ticket is treated as the identity it names,
with no further proof requested for the ticket's lifetime. A ticket
captured from memory (via the same credential-access mechanisms covered
in [Credential access](credential-access.md)) can be loaded into a new
session and reused for as long as it remains valid, without needing the
account's password or hash at all. Where constrained or resource-based
delegation is misconfigured (see
[Delegation and coercion](delegation-and-coercion.md)), the S4U extensions
let a ticket be exchanged for a service ticket impersonating a different
user entirely, within the scope that delegation configuration allows.

## Relevant tools

- [Impacket](tool:impacket)'s `psexec.py`/`wmiexec.py` (NTLM-hash
  authentication), `getTGT.py` (overpass-the-hash), and `getST.py` (S4U
  ticket requests).
- [Rubeus](tool:rubeus) performs the Windows-native equivalents
  (`asktgt`, `s4u`, `ptt` for loading a ticket into the current logon
  session).
- [Evil-WinRM](tool:evil-winrm) accepts NTLM hash authentication directly
  for WinRM sessions.
- [NetExec](tool:netexec) validates NTLM hash credentials across many
  hosts in one pass, for credential-exposure auditing.

## Safe technical references

Confirm whether NTLM authentication is restricted on a host, read-only
(a defensive posture check, not an authentication attempt):

```powershell class=defensive
Get-ItemProperty -Path 'HKLM:\System\CurrentControlSet\Control\Lsa\MSV1_0' -Name RestrictSendingNTLMTraffic
```

List currently cached Kerberos tickets in the current session, to audit
what a host is holding (read-only; does not request or inject anything):

```cmd class=assessment
klist
```

Check whether an account's `msDS-SupportedEncryptionTypes` still permits
RC4, the attribute that keeps overpass-the-hash viable for that account:

```powershell class=assessment
Get-ADUser -Identity USERNAME -Properties msDS-SupportedEncryptionTypes
```

## Important parameters

| Item | Meaning |
|---|---|
| NTLM hash | Password derivative; sufficient on its own for NTLM auth and RC4 Kerberos pre-auth |
| `msDS-SupportedEncryptionTypes` | Which Kerberos encryption types an account accepts; RC4 support enables overpass-the-hash |
| TGT / service ticket | Bearer credential; valid for its lifetime regardless of who presents it |

## Common mistakes

- Assuming disabling NTLM entirely removes this risk class; overpass-the-hash
  and pass-the-ticket require no NTLM traffic at all.
- Treating a captured ticket as having a fixed, short blast radius; its
  actual scope depends on what delegation and group membership the
  account it names actually holds.
- Forgetting that `Protected Users` membership (noted in
  [Fundamentals](fundamentals.md)) specifically blocks NTLM fallback and
  RC4 pre-auth for that account, closing both pass-the-hash and
  overpass-the-hash for it.

## Detection opportunities

- Event 4624 logon type 3 (network) with NTLM authentication package, for
  an account that normally only authenticates interactively or via
  Kerberos, is a pass-the-hash indicator.
- Event 4769 showing `TicketEncryptionType=0x17` (RC4) for an account
  whose `msDS-SupportedEncryptionTypes` should restrict it to AES is an
  overpass-the-hash indicator.
- A ticket's logged session/logon ID appearing on a host it was never
  issued to, or reused across an unusual IP range within its lifetime, is
  a pass-the-ticket indicator.

The relevant ATT&CK techniques are Use Alternate Authentication Material:
Pass the Hash (T1550.002) and Pass the Ticket (T1550.003).

## Mitigation

- Enforce AES-only Kerberos encryption domain-wide and disable RC4 where
  legacy systems allow it, closing overpass-the-hash.
- Enroll privileged accounts in Protected Users, which blocks NTLM
  fallback, RC4 pre-auth, and ticket caching beyond a short lifetime for
  that account.
- Enable Credential Guard to make ticket and hash extraction from memory
  significantly harder on supported endpoints.
- Set conservative maximum ticket lifetimes via Kerberos policy, limiting
  the usable window of a captured ticket.
