---
title: Kerberoasting and AS-REP roasting
description: Why a service ticket or an AS-REP response can be cracked offline for accounts with the right flags set, what makes an account roastable, and the read-only checks that find exposed accounts before an attacker does.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md
related:
  - active-directory/ldap
  - active-directory/fundamentals
  - credentials/kerberos
  - active-directory/bloodhound-and-powerview
references:
  - attack-t1558-003
  - attack-t1558-004
  - ms-kerberos-rc4
---

## Overview

Both techniques exploit the same property of Kerberos: a piece of material
encrypted with an account's password-derived key can be requested by
anyone, then cracked offline at whatever speed the attacker's hardware
allows, with no further interaction against the domain. Kerberoasting
targets service tickets; AS-REP roasting targets the initial
authentication response. Neither needs administrative access — only the
ability to request a ticket, which any authenticated (Kerberoasting) or even
unauthenticated (AS-REP roasting, for the specific accounts it affects) user
can do.

## Purpose

- Explain precisely which accounts are exposed to each technique, since
  most accounts in a domain are not.
- Describe why offline cracking works, without walking through a live
  exploit chain.
- Give read-only checks that find exposed accounts so they can be fixed
  before either technique is used against them.

## Technical explanation

### Kerberoasting

Any authenticated domain account can request a service ticket for any
service with a registered service principal name (SPN) — this is ordinary
Kerberos behaviour, not a bypass. The ticket's body is encrypted with a key
derived from **the target service account's password**, not the
requester's. If that service account is a *user* account (rather than a
computer account, whose password is a long, random, machine-generated
value), the ticket can be taken offline and the account's actual password
recovered by cracking the encrypted portion — exactly as any password hash
is cracked. The practical exposure is therefore every user account carrying
an SPN, found with the [LDAP](ldap.md) filter for `servicePrincipalName=*`,
which is also what [BloodHound and PowerView](bloodhound-and-powerview.md)'s
`-SPN` queries surface.

The encryption type used for the ticket matters: RC4-encrypted tickets
(`etype 0x17`) are dramatically faster to crack than AES-encrypted ones,
because RC4's key derivation is weaker. An account's
`msDS-SupportedEncryptionTypes` attribute controls which types a DC will
issue for it; the account is exposed whenever RC4 remains enabled, even if
AES is also configured.

### AS-REP roasting

Authentication normally starts with the client encrypting a timestamp using
a key derived from its own password and sending it as pre-authentication
proof. An account with the `DON'T REQUIRE PREAUTH` flag set (the
`userAccountControl` bit found in [LDAP](ldap.md)) skips that proof: the DC
replies with an AS-REP whose encrypted part still uses the account's
password-derived key, and an attacker who merely *asked* for authentication
as that named account — with no password of their own required — receives
material crackable the same way as a Kerberoasted ticket. This is rare in a
well-run domain because pre-authentication is enabled by default; it
appears as a deliberate (and usually unnecessary) exception, a legacy
compatibility setting, or a misconfiguration.

### Why offline cracking works at all

Both techniques move the attack from "repeatedly try a password against the
domain controller", which is slow, rate-limited and loud, to "crack a
ciphertext locally with GPU hardware", which is fast and generates no
further domain traffic. The strength of the account's actual password is
what determines whether the crack succeeds — this is the same economics as
any offline password crack, covered generally in
[Credentials: Kerberos](../credentials/kerberos.md).

## Relevant tools

- [Impacket](tool:impacket)'s `GetUserSPNs.py` and `GetNPUsers.py` request
  Kerberoastable tickets and AS-REPs respectively, formatted for cracking
  tools.
- [Rubeus](tool:rubeus) performs the same requests from Windows and can
  target a single account.
- Offline cracking of the resulting material is covered generically in
  [Credential access](credential-access.md); this page stops at ticket
  request, which is the detectable and defensible boundary.

## Safe technical references

Find Kerberoastable and AS-REP-roastable accounts, and their configured
encryption types, without requesting anything (a pure LDAP read):

```powershell class=assessment
Get-ADUser -Filter 'servicePrincipalName -like "*"' -Properties servicePrincipalName, msDS-SupportedEncryptionTypes, PasswordLastSet |
  Select-Object SamAccountName, msDS-SupportedEncryptionTypes, PasswordLastSet
Get-ADUser -Filter 'userAccountControl -band 4194304' -Properties userAccountControl |
  Select-Object SamAccountName
```

Confirm whether RC4 is still permitted domain-wide, which widens exposure
for every roastable account:

```powershell class=defensive
Get-ADDomain | Select-Object DistinguishedName
Get-ADObject -Identity "CN=Policies,CN=System,$((Get-ADDomain).DistinguishedName)" -Properties msDS-SupportedEncryptionTypes
```

Service tickets issued with RC4 — the encryption-type signal for
Kerberoasting having occurred, regardless of whether it succeeded:

```powershell class=defensive
Get-WinEvent -LogName Security -MaxEvents 500 -FilterXPath "*[System[EventID=4769] and EventData[Data[@Name='TicketEncryptionType']='0x17']]"
```

## Important parameters

| Command | Parameter | Meaning |
|---|---|---|
| `Get-ADUser` | `-Filter 'userAccountControl -band 4194304'` | Accounts with Kerberos pre-authentication disabled |
| `msDS-SupportedEncryptionTypes` | bit value | Which Kerberos encryption types a DC will issue for this account; RC4 remaining enabled widens exposure |
| event 4769 | `TicketEncryptionType = 0x17` | A service ticket was issued using RC4 |

## Common mistakes

- Treating every SPN-carrying account as equally exposed; a long, random,
  regularly rotated password defeats offline cracking even with RC4
  enabled.
- Fixing only the specific accounts found roastable today and not the
  domain-wide RC4 policy that keeps producing new ones.
- Assuming AS-REP roasting is rare enough to skip checking for it; a single
  legacy service account with the flag set is enough.

## Detection opportunities

- Event 4769 with `TicketEncryptionType = 0x17` for a user (not computer)
  account is the Kerberoasting signal; a burst of these for many different
  SPNs from one requesting account in a short window is the clearest case.
- Event 4768 for an account with pre-authentication disabled, requested by
  a principal other than that account itself, is the AS-REP roasting
  signal.
- A high rate of Kerberos ticket requests against SPN-carrying accounts
  from a single source host, outside of normal service-ticket renewal
  patterns.

The relevant ATT&CK techniques are Kerberoasting (T1558.003) and AS-REP
Roasting (T1558.004).

## Mitigation

- Use group-managed service accounts (gMSA) wherever possible instead of
  user accounts for services that need an SPN — see
  [Managed accounts and LAPS](managed-accounts-and-laps.md); their passwords
  are long, random and auto-rotated, making offline cracking infeasible.
- Where a user-account SPN cannot be avoided, enforce a long, high-entropy
  password and rotate it regularly.
- Require AES-only Kerberos (`msDS-SupportedEncryptionTypes`) domain-wide
  and remove RC4 support once no legacy dependency remains — see
  Microsoft's RC4 detection and remediation guidance.
- Enable Kerberos pre-authentication for every account; audit and justify
  any exception.
- Alert on event 4769/4768 patterns above rather than relying on prevention
  alone, since the request itself is legitimate Kerberos behaviour.
