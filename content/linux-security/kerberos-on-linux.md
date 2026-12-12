---
title: Kerberos on Linux
description: How Linux hosts joined to Active Directory store Kerberos keys in keytabs and tickets in credential caches, why a readable keytab or ccache lets someone act as that principal, the source notes' kvno, smbclient and ktutil errors corrected, and how to audit and protect these files.
class: sensitive
status: unverified
related:
  - linux-security/index
  - linux-security/ssh-security
  - credentials/kerberos
  - active-directory/lateral-movement
  - tunneling-and-pivoting/index
references:
  - mit-krb5-keytab
  - mit-krb5-ccache
  - mit-krb5-klist
  - mit-krb5-kinit
  - mit-krb5-kvno
  - mit-krb5-ktutil
  - samba-smbclient
  - impacket
  - attack-t1558
  - attack-t1550-003
  - ms-event-4768
  - ms-event-4769
---

## Overview

Linux servers joined to an Active Directory domain (through SSSD, realmd,
Samba winbind or a plain MIT Kerberos configuration) authenticate users and
services with Kerberos, the same protocol Windows uses; see
[Kerberos authentication](../credentials/kerberos.md) for the protocol. Two
kinds of file on these hosts are credentials in their own right: **keytabs**,
which hold a principal's long-term keys, and **credential caches** (ccaches),
which hold tickets already issued. The OSEP notes (10.3.9 to 10.3.12) cover
creating and using keytabs, copying another user's ccache, and using a copied
ccache with Impacket from an attacking machine.

## Purpose

- Know where keytabs and ccaches are, who can read them, and what each one
  allows.
- Understand the steps in the notes well enough to detect them.
- Audit and tighten Kerberos files on Linux hosts you administer.

## Technical explanation

### Keytabs

A keytab stores one or more principals with their keys, so that a service or
script can obtain tickets without a password. The host's own keytab is
`/etc/krb5.keytab` (root only); services and scheduled jobs often have their
own, which the notes find by reading cron jobs and scripts. Anyone who can
read a keytab can request a TGT as each principal in it (`kinit -k -t`) until
the account's password changes.

The notes' first step (OSEP 10.3.10) is not theft: `ktutil` with
`addent -password -p <principal> -k 1 -e rc4-hmac` derives a key from a
password you already know and writes it to a new keytab. That is a way to
reuse a known password non-interactively. Two details:

- `-e rc4-hmac` produces the RC4 key, which is the account's NT hash. Domains
  that have disabled RC4 for Kerberos reject it; `aes256-cts-hmac-sha1-96`
  is the current default type, and its key depends on the principal's salt
  (normally the realm name in upper case and the user name).
- `-k 1` sets the key version number; it must match the account's current
  `msDS-KeyVersionNumber` for services to accept tickets encrypted with it.

### Credential caches

After `kinit` or a Kerberos-authenticated login, tickets are stored in a
ccache. Its location comes from `default_ccache_name` in `/etc/krb5.conf` or
the `KRB5CCNAME` environment variable:

| Type | Example | Notes |
|---|---|---|
| `FILE:` | `/tmp/krb5cc_<uid>` or `/tmp/krb5cc_<uid>_<random>` | The classic location; mode 0600, owned by the user |
| `KEYRING:` | `KEYRING:persistent:<uid>` | Kernel keyring; not a file in `/tmp` |
| `KCM:` | `KCM:` | Held by the SSSD KCM service; the default on recent Fedora and RHEL |

A ccache holds the TGT and any service tickets until they expire (ten hours
is typical, renewable for seven days). Someone who can read it can use those
tickets from any machine that can reach the domain controller, which is a
form of pass-the-ticket (ATT&CK T1550.003). The notes (OSEP 10.3.11) describe
two cases: using the tickets of a live session you control, and, with root,
copying another user's ccache, changing its owner and pointing
`KRB5CCNAME` at the copy. The steps are not reproduced.

### Using a copied ccache from another machine

OSEP 10.3.12 copies the ccache to an attacking machine, installs the MIT
client tools (the Debian package `krb5-user`), adds the domain controller to
`/etc/hosts`, disables `proxy_dns` in the proxychains configuration, opens an
SSH SOCKS tunnel, and runs Impacket scripts (`GetADUsers.py`,
`GetUserSPNs.py`, `psexec.py`) with `-k -no-pass`, which makes them read the
ticket from `KRB5CCNAME`. The host name and DNS steps matter because Kerberos
service tickets name a host, so tools must connect by the name in the ticket,
not by IP address. Tunnelling is covered under
[Tunneling and pivoting](../tunneling-and-pivoting/index.md); the Impacket
actions are covered in [Active Directory](../active-directory/lateral-movement.md).

### Corrections to the notes

- `kvno <service>` requests a **service ticket** for that service using the
  TGT in the cache; the notes' comment calls these "TGTs".
- `smbclient -k` is deprecated in current Samba releases; the replacement is
  `--use-kerberos=required` (with `--use-krb5-ccache=<ccache>` to name a
  cache).
- The notes' Kerberos theory says "if we have access to a user and its
  password, we can create tickets for it"; with a password you request
  tickets from the KDC (`kinit`), you do not create them.
- Example output in the notes shows lab user, host and realm names and ticket
  times; they are not reproduced.

## Relevant tools

| Tool | Use here |
|---|---|
| [MIT Kerberos clients](tool:mit-kerberos-clients) | `kinit`, `klist`, `kdestroy`, `kvno` and `ktutil` |
| [Impacket](tool:impacket) | Python AD tools that accept a ccache through `KRB5CCNAME` with `-k -no-pass` |
| [smbclient](tool:smbclient) | SMB client with Kerberos support |
| [proxychains-ng](tool:proxychains-ng) | Sends tool traffic through a SOCKS tunnel |

## Safe technical references

Your own tickets, with encryption types and flags:

```bash class=administration
klist -e -f
```

The ccache type and location in use:

```bash class=assessment
echo "${KRB5CCNAME:-not set}"; grep -E 'default_ccache_name|default_realm' /etc/krb5.conf /etc/krb5.conf.d/* 2>/dev/null
```

File credential caches on the host and their owners (other users' caches
should not be readable):

```bash class=assessment
ls -l /tmp/krb5cc_* 2>/dev/null
```

Keytabs on the host and their permissions (root, so that unreadable ones are
listed too):

```bash class=defensive
sudo find / -xdev \( -name '*.keytab' -o -name 'krb5.keytab' \) -printf '%m %u:%g %p\n' 2>/dev/null
```

Principals, key versions and encryption types in a keytab, without key
material:

```bash class=administration
sudo klist -k -t -e /etc/krb5.keytab
```

Realm membership on hosts joined with realmd:

```bash class=administration
realm list
```

Destroy your own tickets at the end of a session:

```bash class=administration
kdestroy
```

## Important parameters

| Option | Command | Meaning |
|---|---|---|
| `-k -t <keytab>` | `kinit` | Get a TGT using a key from a keytab instead of a password |
| `-R` | `kinit` | Renew a renewable TGT |
| `-e`, `-f` | `klist` | Show encryption types; show ticket flags |
| `-k -t` | `klist` | List keytab entries with timestamps |
| `-c <ccache>` | `klist`, `kinit`, `kvno` | Use a specific credential cache |
| `addent -password -p <principal> -k <kvno> -e <enctype>` | `ktutil` | Add a key derived from a password |
| `wkt <file>`, `rkt <file>` | `ktutil` | Write or read a keytab |
| `KRB5CCNAME` | Environment variable | Credential cache to use |
| `-k -no-pass` | Impacket scripts | Use Kerberos with the ticket from `KRB5CCNAME` |
| `--use-kerberos=required` | `smbclient` | Authenticate with Kerberos (replaces `-k`) |

## Common mistakes

- Connecting to services by IP address with Kerberos: tickets name hosts, so
  the tool must use the host name the service principal uses.
- Clock skew of more than five minutes between client and KDC, which makes
  every request fail.
- Using `rc4-hmac` keys in domains where RC4 is disabled.
- Leaving copied ccaches and keytabs in `/tmp` after a test; they remain
  valid until the tickets expire or the password changes.
- Running `klist -K`, which prints key material, on a production keytab.

## Detection opportunities

- On domain controllers: TGT requests (4768) and service-ticket requests
  (4769) for a user from a host that user does not use, or RC4 tickets
  (encryption type `0x17`) in a domain that uses AES.
- On Linux hosts: reads of `/etc/krb5.keytab` and service keytabs by
  processes other than the services that own them (auditd
  `-w /etc/krb5.keytab -p r`); root copying files from `/tmp/krb5cc_*`;
  `KRB5CCNAME` pointing at another user's cache.
- Kerberos traffic to the KDC (TCP and UDP 88) from hosts that are not
  domain members, or through SOCKS tunnels.

## Mitigation

- Keep keytabs owned by the service account with mode 0600, give each
  service its own principal, and rotate keys (for example with
  `adcli update` or `msktutil`) on a schedule.
- Use the KCM or KEYRING ccache types instead of files in `/tmp`, and keep
  ticket lifetimes short.
- Disable RC4 for Kerberos in the domain and use AES keys only.
- Limit root on domain-joined hosts: root can read every cache and keytab on
  the host.
- Add privileged accounts to the Protected Users group and keep them off
  ordinary Linux servers.
