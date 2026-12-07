---
title: Directory services
description: Enumerate Kerberos (88) and LDAP (389, 636, 3268, 3269) on domain controllers — the root DSE, anonymous binds, naming contexts, and what user enumeration through Kerberos reveals.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §4
related:
  - active-directory/ldap
  - active-directory/enumeration
  - credentials/kerberos
  - active-directory/roasting
  - information-gathering/dns-enumeration
references:
  - attack-t1087-002
  - attack-t1558-004
  - rfc-4511
  - rfc-4120
  - openldap-ldapsearch
  - ms-ldap-signing
  - ms-event-4768
  - ms-event-4771
  - nmap-nsedoc
---

## Overview

Ports 88 (Kerberos) and 389 (LDAP) together almost always mean an Active
Directory domain controller, usually with 636 (LDAP over TLS), 3268 and 3269
(global catalog, plain and TLS), 53 (DNS) and 445 (SMB). From outside the
domain, a few unauthenticated queries reveal the domain name, the controller's
host name, the functional level and sometimes far more. OpenLDAP and other
directory servers answer the same LDAP queries.

## Purpose

- Confirm the host is a domain controller and learn the domain's
  distinguished name, DNS name and functional level.
- Test whether anonymous binds can read directory objects.
- Understand how Kerberos responses reveal whether a user name exists, so the
  risk of user enumeration can be reported and detected.
- Hand off to authenticated enumeration on the
  [Active Directory](../active-directory/index.md) pages once credentials are
  issued.

## Technical explanation

### The root DSE

Every LDAP server publishes a root DSE: an entry with an empty base DN that
any client may read without binding. It lists `namingContexts` (the domain,
configuration and schema partitions), `defaultNamingContext`,
`dnsHostName`, `supportedLDAPVersion`, `supportedSASLMechanisms` and, on
Active Directory, `domainFunctionality` and `forestFunctionality`.

### Anonymous and authenticated binds

Active Directory allows an anonymous bind but, by default, lets it read only
the root DSE. If *dsHeuristics* has been changed to allow anonymous reads,
the whole directory may be readable without credentials. Any authenticated
domain user can read most of the directory by default, which is why
enumeration with a low-privileged account is so productive; see
[LDAP](../active-directory/ldap.md).

### Global catalog

Ports 3268 and 3269 serve a read-only partial copy of every domain in the
forest. Queries there find objects in other domains without knowing which
controller holds them.

### Signing and channel binding

LDAP on 389 without signing, and LDAPS without channel binding, can be
targets of NTLM relay. Domain controllers report whether clients use
unsigned binds (event 2889 in the Directory Service log when diagnostic
logging is raised).

### Kerberos user enumeration

When a client asks the KDC for a ticket-granting ticket (AS-REQ) without
pre-authentication data, the KDC's error differs by account state:
`KDC_ERR_C_PRINCIPAL_UNKNOWN` for a name that does not exist and
`KDC_ERR_PREAUTH_REQUIRED` for one that does. Tools exploit this to test user
names without a password. Accounts that do not require pre-authentication
return an AS-REP that can be cracked offline (AS-REP roasting); that is
covered as a concept on [Roasting](../active-directory/roasting.md), and
ticket forgery on [Domain persistence](../active-directory/domain-persistence.md).

## Relevant tools

| Tool | Use |
|---|---|
| [ldapsearch](tool:ldapsearch) | Read the root DSE and query the directory |
| [Nmap](tool:nmap) | `ldap-rootdse`, `ldap-search`, `krb5-enum-users` |
| [NetExec](tool:netexec) | `nxc ldap` for domain information with credentials |
| [Kerbrute](tool:kerbrute) | Kerberos user enumeration and password spraying (described, not shown) |
| [Impacket](tool:impacket) | `GetNPUsers.py`, `GetUserSPNs.py` (see the Active Directory pages) |
| [ldapdomaindump](tool:ldapdomaindump) | Dumps users, groups and computers to HTML and JSON with credentials |

## Safe technical references

Read the root DSE anonymously:

```bash
ldapsearch -x -H ldap://<dc> -s base -b '' namingContexts defaultNamingContext dnsHostName
nmap -p 389 --script ldap-rootdse <dc>
```

Test whether an anonymous bind can read the domain partition (a
`successful bind must be completed` error means it cannot):

```bash
ldapsearch -x -H ldap://<dc> -b 'DC=<domain>,DC=<tld>' -s one '(objectClass=*)' dn
```

Run the non-brute-force LDAP scripts:

```bash
nmap -n -sV -p 389,636,3268,3269 --script "ldap-* and not brute" <dc>
```

Query the global catalog for an object anywhere in the forest, with an
account issued for the assessment:

```bash
ldapsearch -x -H ldap://<dc>:3268 -D '<user>@<domain>' -W -b '' '(sAMAccountName=<name>)' distinguishedName
```

## Important parameters

| Parameter | Meaning |
|---|---|
| `-x` | Simple bind (anonymous when no `-D` is given) |
| `-H ldap://<host>[:port]` | Server URI; `ldaps://` for TLS on 636 or 3269 |
| `-b ''` with `-s base` | Read the root DSE |
| `-b 'DC=...'` | Search base, the domain's distinguished name |
| `-s base|one|sub` | Search only the base entry, one level, or the whole subtree |
| `-D '<user>@<domain>' -W` | Bind as a user and prompt for the password |
| `-Z` / `-ZZ` | Request StartTLS / require it |
| `-LLL` | LDIF output without comments |

## Common mistakes

- Using `ldapsearch -h <host>`: the `-h` option was removed from OpenLDAP
  2.5 and later; use `-H ldap://<host>`.
- Script names from old notes: there are no `kerberos-enum-users`,
  `kerberos-brute` or `krb5-scan` NSE scripts and no `krb5-brute` tool. The
  real script is `krb5-enum-users`.
- Treating a 3268 result as complete: the global catalog holds only a subset
  of attributes.
- Running user enumeration or AS-REP requests without approval. They create
  authentication events on every domain controller and count toward lockout
  when combined with password guesses.

## Detection opportunities

- Event 4768 (TGT requested) with result code `0x6` (unknown principal) in
  bulk from one address indicates Kerberos user enumeration; 4771 with
  failure code `0x18` indicates password guessing.
- 4768 with pre-authentication type `0` shows requests for accounts that do
  not require pre-authentication (AS-REP roasting).
- LDAP queries for the whole directory from a workstation: Microsoft
  Defender for Identity and LDAP query logging (Directory Service event 1644
  with expensive-query thresholds) can surface them.
- Event 2889 on domain controllers lists clients that bind without signing.

## Mitigation

- Leave anonymous LDAP reads disabled (default `dsHeuristics`).
- Require LDAP signing and LDAPS channel binding on domain controllers.
- Require Kerberos pre-authentication on every account; alert on accounts
  with `DONT_REQ_PREAUTH`.
- Restrict access to 88, 389, 636, 3268 and 3269 to networks that need to
  authenticate; do not expose domain controllers to the internet.
- Enforce strong passwords and lockout policies so enumerated names cannot
  be turned into access.
