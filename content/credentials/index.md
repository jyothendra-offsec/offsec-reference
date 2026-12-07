---
title: Credentials and authentication
description: How passwords, hashes and tickets are attacked and protected — online guessing, offline cracking, default credentials, credentials left in files, Windows credential stores, NTLM and Kerberos — with the authentication events that reveal each attack.
class: defensive
---

Most intrusions turn on credentials: a guessed or default password gets the
first foothold, a password in a script or a hash in memory gets the next
host, and a domain administrator's ticket or the `krbtgt` key ends the
assessment. The source notes cover this in OSCP chapter 6 (password attacks)
and OSEP chapter 9 (credentials), with related material in the Windows
privilege escalation and Active Directory chapters. These pages explain each
technique, correct the commands and protocol details that the notes get
wrong, and keep the commands to read-only checks.

## Pages

| Page | Covers | Main counter-measures |
|---|---|---|
| [Online password attacks](password-attacks.md) | Brute force and spraying with Hydra and NetExec, web login forms, wordlists | MFA, lockout, banned passwords, reduced exposure |
| [Password cracking and hash formats](password-cracking.md) | Hash identification, hashcat modes (corrected), protected files, Linux shadow formats, rules, time estimates | Slow salted hashing, long passphrases, protecting hash stores |
| [Default credentials](default-credentials.md) | Vendor defaults, common combinations, guessing order | Change at deployment, unique per-device passwords, inventory |
| [Credential hunting](credential-hunting.md) | Passwords in files, histories, answer files, VNC settings, dot-files | Secrets managers, clean-up, secret scanning |
| [Windows credential stores](windows-credential-stores.md) | SAM, LSA secrets, cached credentials, LSASS, NTDS.dit, DPAPI, Mimikatz | LSA protection, Credential Guard, tiering, LAPS |
| [NTLM](ntlm.md) | NT hashes, Net-NTLMv2 capture and cracking, relay, pass-the-hash | SMB/LDAP signing, LLMNR off, NTLM restriction |
| [Kerberos](kerberos.md) | Protocol, encryption types, pass-the-ticket, overpass-the-hash, forged tickets | AES only, `krbtgt` resets, Protected Users |

Active Directory-specific attacks on the same material (Kerberoasting,
AS-REP roasting, DCSync, delegation) are in the
[Active Directory](../active-directory/index.md) section.

## How the pieces connect

| You have | You can | Page |
|---|---|---|
| A user name list | Guess or spray passwords online | [Online password attacks](password-attacks.md) |
| Local administrator on a host | Read SAM, LSA secrets, cached credentials, LSASS | [Windows credential stores](windows-credential-stores.md) |
| An NT hash | Crack it, pass it over NTLM, or request Kerberos tickets with it | [NTLM](ntlm.md), [Kerberos](kerberos.md) |
| A Net-NTLMv2 response | Crack it offline, or relay it live; not pass it | [NTLM](ntlm.md) |
| A Kerberos ticket | Use it until it expires (pass-the-ticket) | [Kerberos](kerberos.md) |
| A service account's key | Forge service tickets for that service | [Kerberos](kerberos.md#forged-tickets) |
| The `krbtgt` key | Forge tickets for any account | [Kerberos](kerberos.md#forged-tickets) |

## Authentication monitoring

The events below cover most of the attacks in this section. They need the
"Audit Logon", "Audit Credential Validation", "Audit Kerberos Authentication
Service" and "Audit Kerberos Service Ticket Operations" advanced audit
policies, and domain controller logs collected centrally.

| Event | Logged on | Meaning | Watch for |
|---|---|---|---|
| 4624 | Target host | Successful logon | Logon type 3 with NTLM between workstations; type 9 (`NewCredentials`); type 10 from unusual sources |
| 4625 | Target host | Failed logon | Many accounts failing from one source (spraying); many failures for one account (brute force) |
| 4648 | Source host | Logon with explicit credentials | Paired with type 9 logons (pass-the-hash tooling) |
| 4740 | Domain controller | Account locked out | Bursts across many accounts |
| 4768 | Domain controller | TGT requested | RC4 pre-authentication for AES-capable accounts; result code `0x6` for unknown users (enumeration) |
| 4769 | Domain controller | Service ticket requested | RC4 (`0x17`) tickets; one account requesting many SPNs (Kerberoasting) |
| 4771 | Domain controller | Kerberos pre-authentication failed | Failure code `0x18` (bad password) across many accounts |
| 4776 | Domain controller or member | NTLM credential validation | Failures from one workstation across many accounts |
| Sysmon 10 | Any host | Process access | Handles to `lsass.exe` from unexpected processes |

## Related sections

OSCP chapter 6 and OSEP chapter 9 are distributed across the pages above;
each page lists its exact source sections. NetExec, which the OSCP notes
cover at length in section 6.20, is on [NetExec](../active-directory/netexec.md).
