---
title: Kerberos authentication and ticket attacks
description: How Kerberos issues and checks tickets in an Active Directory domain, what keys protect each part, how pass-the-ticket, overpass-the-hash and forged tickets reuse that material — with the source notes' protocol and command errors corrected, read-only ticket and encryption-type checks, and the RC4, krbtgt and Protected Users controls.
class: sensitive
status: unverified
related:
  - credentials/index
  - credentials/ntlm
  - credentials/windows-credential-stores
  - active-directory/roasting
  - active-directory/delegation-and-coercion
  - active-directory/domain-persistence
  - active-directory/pass-the-hash
  - linux-security/kerberos-on-linux
references:
  - ms-kerberos
  - rfc-4120
  - attack-t1558
  - attack-t1558-001
  - attack-t1558-002
  - attack-t1558-003
  - attack-t1558-004
  - attack-t1550-003
  - ms-event-4768
  - ms-event-4769
  - ms-event-4771
  - ms-kerberos-rc4
  - ms-krbtgt-reset
  - ms-credential-guard
  - ms-protected-users
  - ms-gmsa
  - ms-klist
  - mit-krb5-ccache
  - evil-winrm-readme
---

## Overview

Kerberos is the default authentication protocol in Active Directory. Instead
of proving a password to every server, a user proves it once to the Key
Distribution Center (KDC, on every domain controller) and receives tickets
that servers accept without contacting the KDC. Tickets and the keys behind
them are therefore valuable: a stolen ticket works until it expires, a
stolen key mints new tickets, and the `krbtgt` key mints tickets for anyone.
The source notes describe the protocol, pass-the-ticket with Mimikatz and
Impacket, and the Mimikatz commands for overpass-the-hash and golden and
silver tickets. Roasting attacks, which crack keys from tickets, are on
[Roasting](../active-directory/roasting.md).

## Purpose

- Understand which key encrypts which part of each Kerberos message, since
  every Kerberos attack follows from that.
- Tell the ticket attacks apart by what they need and what they leave in the
  logs.
- Check encryption types, ticket lifetimes and the `krbtgt` account in your
  own domain.

## Technical explanation

### How Kerberos works

| Step | Message | Protected with |
|---|---|---|
| 1 | **AS-REQ**: the client asks the KDC for a TGT; with pre-authentication it includes a timestamp encrypted with the user's key | User's key (derived from the password) |
| 2 | **AS-REP**: the KDC returns the TGT and a session key | TGT encrypted with the **`krbtgt`** key; the session-key part encrypted with the **user's** key |
| 3 | **TGS-REQ**: the client presents the TGT and asks for a ticket to a service principal name (SPN) | TGT session key |
| 4 | **TGS-REP**: the KDC returns a service ticket | Ticket encrypted with the **service account's** key |
| 5 | **AP-REQ**: the client presents the service ticket to the server | Server decrypts it with its own key; no KDC contact |

The notes say the AS-REP returns "a TGT encrypted with the user's password
hash". The TGT itself is encrypted with the `krbtgt` key, which the user never
has; only the accompanying session-key part uses the user's key. That part
is what AS-REP roasting cracks when pre-authentication is disabled. The
notes' other summary (11.3) describes golden and silver tickets as "forging
TGS tickets using cracked SPN password hashes"; only silver tickets are
service tickets forged with a service account's key, while golden tickets
are TGTs forged with the `krbtgt` key.

"TGS" in the notes means a service ticket; strictly, the TGS is the KDC's
ticket-granting service. By default a user's TGT is valid for 10 hours and
renewable for 7 days (domain Kerberos policy).

### Keys and encryption types

Every account has long-term keys derived from its password: RC4-HMAC (which
is simply the NT hash), AES128 and AES256. The encryption type chosen for a
ticket decides how hard it is to crack and which material can forge or
request it. RC4 tickets (type `0x17` in events) crack quickly and can be
requested with an NT hash alone; AES (`0x11`, `0x12`) uses salted keys with
4,096 PBKDF2 iterations. Microsoft is removing RC4 from default Kerberos
use, with audit events on domain controllers and default changes delivered
through 2026 updates.

### Pass-the-ticket

Tickets live in LSASS for each logon session. An administrator on a host can
export every session's tickets (`sekurlsa::tickets /export` writes `.kirbi`
files) and inject one into another session with `kerberos::ptt`; `klist` then
shows it, and network access uses the stolen identity until the ticket
expires. A user's own tickets can be exported without administrative rights,
because they belong to the user's session; the notes' requirement table
(SYSTEM or local administrator) applies to other users' tickets.

From Linux, the notes convert the `.kirbi` file to a credential cache
(ccache), point `KRB5CCNAME` at it and use Impacket's `psexec.py -k -no-pass`
or Evil-WinRM. Two commands in the notes do not work as written:

- `kirbi2ccache <file>.kirbi > <file>.ccache`: the converters (minikerberos's
  `kirbi2ccache`, installed by pip as `minikerberos-kirbi2ccache`, and
  Impacket's `ticketConverter.py`) take the output file name as a second
  argument and do not write the ticket to standard output.
- `evil-winrm -k -no-pass -u <user> -d <domain>`: in Evil-WinRM `-k` is the
  path of a private key for certificate authentication and there is no `-d`.
  Kerberos is selected with `-r <REALM>` (and an entry in `krb5.conf`), with
  `-K <ticket-file>` for a ccache or kirbi file.

The notes then run `wmic /node:<host> process call create` with the injected
ticket; WMIC is deprecated in current Windows.

### Overpass-the-hash and pass-the-key

With an account's NT hash or AES key, Mimikatz `sekurlsa::pth` (with `/rc4:`,
`/aes128:` or `/aes256:`) starts a process whose Kerberos requests are made
with that key, so the KDC issues a genuine TGT. This turns a stolen hash into
Kerberos tickets and works where NTLM is blocked. Using `/rc4:` produces RC4
pre-authentication for accounts that normally use AES, which is a detection
point.

### Forged tickets

- **Golden ticket**: a TGT built offline with the `krbtgt` key, for any user
  and any groups, with any lifetime (Mimikatz defaults to ten years). Every
  domain controller accepts it until `krbtgt`'s password is changed twice.
- **Silver ticket**: a service ticket built offline with a service account's
  or computer's key, accepted by that service only. The KDC never sees it, so
  no 4768 or 4769 event is logged for it.

Both are built with `kerberos::golden` in Mimikatz; a silver ticket adds
`/target` and `/service`. The notes also list a `kerberos::silver` command,
which does not exist. Golden and silver tickets are persistence techniques;
see [Domain persistence](../active-directory/domain-persistence.md).

### Kerberos from Linux hosts

Linux machines joined to a domain keep keytabs (`/etc/krb5.keytab`) and
credential caches (`/tmp/krb5cc_*`). The OSEP notes reuse those files with
Impacket; that material is covered on
[Kerberos on Linux](../linux-security/kerberos-on-linux.md).

## Relevant tools

| Tool | Use here |
|---|---|
| [Mimikatz](tool:mimikatz) | Exports, injects and forges tickets; overpass-the-hash |
| [Rubeus](tool:rubeus) | C# Kerberos toolkit for the same operations |
| [Impacket](tool:impacket) | `getTGT`, `getST`, `ticketer`, `ticketConverter` and `-k` support in its scripts |
| [minikerberos](tool:minikerberos) | kirbi and ccache conversion used in the notes |
| [Evil-WinRM](tool:evil-winrm) | WinRM client with Kerberos ticket support (`-r`, `-K`) |
| [MIT Kerberos clients](tool:mit-kerberos-clients) | `kinit`, `klist` on Linux |

## Safe technical references

List the tickets in your own logon session, and the details of your TGT:

```cmd class=administration
klist
```

```cmd class=administration
klist tgt
```

On Linux, the tickets in the current credential cache with their encryption
types:

```bash class=administration
klist -e
```

When was `krbtgt`'s password last changed? Microsoft's reset guidance applies
if the answer is "years ago":

```powershell class=defensive
Get-ADUser krbtgt -Properties PasswordLastSet | Select-Object Name, PasswordLastSet
```

Service accounts with SPNs, their configured encryption types and password
age (roastable accounts with old passwords are the priority):

```powershell class=assessment
Get-ADUser -Filter 'servicePrincipalName -like "*"' -Properties servicePrincipalName, msDS-SupportedEncryptionTypes, PasswordLastSet |
  Select-Object SamAccountName, msDS-SupportedEncryptionTypes, PasswordLastSet
```

Service tickets issued with RC4 on a domain controller, the signal for both
legacy dependencies and Kerberoasting:

```powershell class=defensive
Get-WinEvent -LogName Security -MaxEvents 500 -FilterXPath "*[System[EventID=4769] and EventData[Data[@Name='TicketEncryptionType']='0x17']]"
```

## Important parameters

| Item | Meaning |
|---|---|
| `0x17`, `0x11`, `0x12` | Ticket encryption types RC4-HMAC, AES128, AES256 in 4768/4769 |
| `msDS-SupportedEncryptionTypes` | Encryption types an account supports (bit flags: 0x4 RC4, 0x8 AES128, 0x10 AES256) |
| `KRB5CCNAME` | Environment variable naming the ccache file that Linux tools use |
| `-k -no-pass` | Impacket: use Kerberos from the ccache, do not prompt for a password |
| `-r <REALM>`, `-K <file>` | Evil-WinRM: Kerberos realm, ticket file |
| `/rc4:`, `/aes128:`, `/aes256:` | Mimikatz `sekurlsa::pth` key types for overpass-the-hash |
| Maximum lifetime for user ticket | Domain Kerberos policy; default 10 hours, renewal 7 days |

## Common mistakes

- Confusing the TGT's encryption (`krbtgt`) with the AS-REP's session-key
  part (user key).
- Using IP addresses with Kerberos tools: tickets are bound to service names,
  so targets must be given by host name, with working DNS or `/etc/hosts`.
- Clock skew over five minutes between the client and the KDC, which makes
  every request fail.
- Injecting a ticket into a session and then connecting with explicit
  credentials, which bypasses the injected ticket. The notes' examples do
  this (`PsExec.exe -u <domain>\<user>` and `Enter-PSSession -Credential`);
  with a ticket in the session, omit the credential options.
- Leaving exported `.kirbi` and `.ccache` files on hosts after a test.

## Detection opportunities

| Technique | Signals |
|---|---|
| Ticket export | LSASS access (Sysmon 10); `.kirbi` files created; Mimikatz or Rubeus command lines and script blocks |
| Pass-the-ticket | 4624 Kerberos network logons for a user from a host the user never logged on to; tickets used from a different IP than the one in the 4768 for that TGT |
| Overpass-the-hash | 4768 with pre-authentication type RC4 (`0x17`) for accounts that normally use AES; 4624 logon type 9 on the source host |
| Golden ticket | 4769 without a preceding 4768 for the account on any DC; ticket lifetimes beyond policy; non-existent or disabled accounts in 4769/4624; Microsoft Defender for Identity alerts |
| Silver ticket | No KDC events; anomalies only on the target (logons with unusual group SIDs, PAC validation failures) |
| RC4 use | 4768/4769 with `0x17`, which also reveals roasting |

## Mitigation

- Remove RC4: give all accounts AES keys (reset old passwords), set
  `msDS-SupportedEncryptionTypes` to AES only, and follow Microsoft's RC4
  remediation guidance.
- Reset the `krbtgt` password twice on a regular schedule and after any
  suspected compromise, following Microsoft's reset procedure.
- Use group managed service accounts or long random passwords for every
  account with an SPN.
- Put privileged users in Protected Users (AES only, 4-hour TGTs, no
  delegation) and enable Credential Guard to keep TGTs and keys out of reach
  of LSASS dumping.
- Keep domain administrators off workstations and member servers, so their
  tickets are not there to steal.
