---
title: Password cracking and hash formats
description: How captured password hashes are identified and cracked offline — hashcat modes (with the source's mode table corrected), hashes from protected Office, PDF, ZIP, KeePass and SSH key files, Linux shadow formats, rules, keyspace and time estimates, and the storage and policy choices that make cracking fail.
class: sensitive
status: unverified
related:
  - credentials/index
  - credentials/password-attacks
  - credentials/ntlm
  - credentials/windows-credential-stores
  - linux-security/users-and-passwords
  - active-directory/roasting
references:
  - attack-t1110-002
  - attack-t1555-005
  - attack-t1552-004
  - attack-t1003-008
  - hashcat-wiki
  - hashcat-example-hashes
  - hashcat-rule-based
  - hashcat-mask-attack
  - john
  - keepass-security
  - man-shadow
  - nist-800-63b
  - owasp-cs-password-storage
  - hashes-com-identifier
---

## Overview

Password cracking tests guesses against a hash offline. Nothing reaches the
system the hash came from, so lockout policies and login logs play no part;
the only limits are the hash algorithm's cost, the hardware and the quality
of the guesses. The source notes cover identifying hash types, hashcat
modes, extracting crackable hashes from protected files, Linux shadow
hashes, rule-based mutation and estimating how long an exhaustive search
takes.

## Purpose

- Identify what a hash is and which hashcat mode or John format reads it.
- Understand why some hashes fall in seconds and others are impractical.
- Use the same arithmetic to judge password policies and storage choices.

## Technical explanation

### Identifying hashes

The format usually gives the type away: a `$<id>$` prefix names a Unix
crypt scheme, `$krb5tgs$` and `$krb5asrep$` mark Kerberos material, and
`user::domain:challenge:...` is a Net-NTLM response. Bare hexadecimal is
ambiguous: 32 hex characters can be MD5, NTLM or several others. Context
(where the hash came from) settles what the format cannot. hashID and
`hashcat --identify <file>` list candidates; online identifiers do the same but
receive the hash.

### Hash modes

The OSCP notes include a table of hashcat modes. Several rows are wrong; the
corrected table below was checked against `hashcat --hash-info` (hashcat
6.2.6):

| Hash | Mode (`-m`) | Format | Correction to the source |
|---|---|---|---|
| MD5 (raw) | 0 | 32 hex characters | Source shows `$1$salt$hash`, which is md5crypt (500) |
| md5crypt | 500 | `$1$<salt>$<hash>` | — |
| SHA-1 (raw) | 100 | 40 hex characters | Source shows `hash:salt`; salted SHA-1 is a different mode (110, `sha1($pass.$salt)`) |
| SHA-256 / SHA-512 (raw) | 1400 / 1700 | 64 / 128 hex characters | — |
| sha512crypt | 1800 | `$6$<salt>$<hash>` | — |
| bcrypt | 3200 | `$2a$`, `$2b$`, `$2y$` | — |
| NTLM | 1000 | 32 hex characters | — |
| Net-NTLMv1 (and v1 with ESS) | 5500 | `user::domain:lm:nt:challenge` | Source lists NTLMv1-ESS as a separate row; it is the same mode |
| Net-NTLMv2 | 5600 | `user::domain:challenge:ntproofstr:blob` | — |
| Domain Cached Credentials (MS-Cache v1) | 1100 | `<hash>:<username>` | Source shows `username:hash` |
| Domain Cached Credentials 2 (MS-Cache v2) | 2100 | `$DCC2$10240#<username>#<hash>` | Source shows `domain\username:hash:salt` |
| Kerberos 5 TGS-REP, RC4 (Kerberoasting) | 13100 | `$krb5tgs$23$*user$realm$spn*$...` | Listed twice in the source |
| Kerberos 5 AS-REP, RC4 (AS-REP roasting) | 18200 | `$krb5asrep$23$user@realm:...` | Listed twice in the source |
| bcrypt(md5) | 25600 | `$2a$...` | Source labels 25600 as "LDAP MD5 `{MD5}`"; that is wrong |

Kerberos tickets encrypted with AES instead of RC4 use other modes (19600
and 19700 for TGS-REP, 19800 and 19900 for pre-authentication) and are far
slower to crack. See [Kerberos](kerberos.md).

### Protected files

Encrypted documents and key stores do not contain a password hash as such.
John the Ripper's `*2john` helpers read the file and print the material
needed to test a password (salt, verifier, iteration count) as one line that
John, and in most cases hashcat, can attack. The helpers ship with John's
"jumbo" edition, as on Kali; the core package of some distributions omits
them.

| File | Helper | hashcat modes | Notes |
|---|---|---|---|
| Office documents | `office2john` | 9400, 9500, 9600 (Office 2007, 2010, 2013 and later); 9700/9800 for 97–2003 | Modern Office encryption is slow by design |
| PDF | `pdf2john` | 10400–10700 by PDF version | `pdfcrack` is an alternative used in the source |
| ZIP | `zip2john` | 13600 for WinZip AES; 17200–17230 for classic PKZIP | Source uses 13600 for every ZIP; classic ZipCrypto archives need the 172xx modes |
| KeePass | `keepass2john` | 13400 | See below |
| SSH private keys | `ssh2john` | 22911–22951 by key format | Cracks the passphrase that protects the key |

The helpers prefix each line with the file name (`Database:$keepass$...`).
John ignores the prefix; hashcat does not, so either strip it, as the notes
say, or run hashcat with `--username`, which skips everything before the
first colon.

KeePass mode 13400 covers KeePass 1 and KeePass 2 databases that use the AES
key derivation function. Databases protected with Argon2, available since the
KDBX 4 format, are not covered by that mode in hashcat 6.2.6. Once a database
is opened with its master password, the notes browse it with `kpcli`: `ls`
lists groups and entries, `show -f <entry>` shows an entry with the password
in clear (`-f`), and `get <entry> <field>` prints a single field.

The SSH example in the notes runs `chmod 600` on the key first. That is
needed before `ssh` will use the key, not for `ssh2john`.

### Linux password hashes

`/etc/shadow` stores one hash per account in crypt format. The prefix names
the scheme:

| Prefix | Scheme | hashcat mode |
|---|---|---|
| `$1$` | md5crypt | 500 |
| `$5$` | sha256crypt | 7400 |
| `$6$` | sha512crypt | 1800 |
| `$2b$`, `$2y$` | bcrypt | 3200 |
| `$y$` | yescrypt | none in hashcat 6.2.6; John can use the system's `crypt` format |

The notes assume `$6$`. Debian 11 and later and Ubuntu 22.04 and later hash
new passwords with yescrypt (`$y$`), which is much more expensive to attack.
Only the hash field (between the first and second colon) is cracked; a `!`
or `*` there means the password is locked or unset.

### Rules and mutation

A wordlist only finds passwords that are on it. Rules turn each word into
variants: capitalise the first letter, append digits or a year, substitute
`@` for `a`, reverse, duplicate. hashcat applies a rule file with `-r` (the
notes use `best64.rule`, shipped with hashcat) and John with `--rules`. Rules
multiply the candidate count by the number of rules, so a short list with a
good rule set often beats a huge list without one. Mask attacks (`-a 3`)
cover structured passwords such as a word followed by four digits without a
wordlist at all.

### Estimating cracking time

The number of candidates for an exhaustive search is the size of the
character set raised to the password length. Dividing it by the measured
hash rate gives the worst-case time; on average a match is found halfway.
The notes' example: 62 characters (`a–z`, `A–Z`, `0–9`) and five characters
give 62⁵ ≈ 916 million candidates, under a second at a billion hashes per
second. Eight characters give 62⁸ ≈ 2.2 × 10¹⁴, about six hours at ten
billion NTLM hashes per second; current high-end GPUs benchmark well above
that rate for NTLM. The same eight characters stored with bcrypt or yescrypt
would take years, because each guess costs thousands of times more.

### Online lookup services

CrackStation and Hashes.com look hashes up in tables of previously cracked
values. They only help with unsalted, fast hashes, and submitting a hash
gives it to a third party. Never submit hashes from client systems.

## Relevant tools

| Tool | Use here |
|---|---|
| [hashcat](tool:hashcat) | GPU cracking; mode table above |
| [John the Ripper](tool:john-the-ripper) | CPU cracking and the `*2john` extraction helpers |
| [hashID](tool:hashid) | Suggests hash types and the matching hashcat mode |
| [PDFCrack](tool:pdfcrack) | PDF password recovery used in the source |
| [kpcli](tool:kpcli) | Command-line KeePass client |
| [CrackStation](tool:crackstation) | Online lookup of unsalted hashes (not for client data) |
| [Hashes.com](tool:hashescom) | Online identifier and lookup (not for client data) |
| [SecLists](tool:seclists) | Password lists |

## Safe technical references

Show the expected input format of a mode before preparing a hash file:

```bash class=administration
hashcat --hash-info -m 5600
```

Suggest a hash type and its hashcat mode:

```bash class=assessment
hashid -m '<hash>'
```

Measure this machine's speed for one mode, as the input to a time estimate:

```bash class=administration
hashcat -b -m 1000
```

Worst-case candidates for a character set and length (here 62 characters,
length 8):

```bash class=administration
python3 -c "print(62**8)"
```

On your own Linux systems, list which hash scheme each account uses without
printing the hashes; anything other than `$y$`, `$7$` or `$6$`, or an empty
field, needs attention:

```bash class=defensive
sudo awk -F: '$2 == "" {print $1": no password"} $2 ~ /^\$/ {split($2, a, "$"); print $1": $" a[2] "$"}' /etc/shadow
```

Check which scheme new passwords get on Debian and Ubuntu (the `pam_unix`
line) and for tools that read `login.defs`:

```bash class=administration
grep -E 'pam_unix' /etc/pam.d/common-password; grep -E '^ENCRYPT_METHOD' /etc/login.defs
```

## Important parameters

| Option | Tool | Meaning |
|---|---|---|
| `-m <mode>` | hashcat | Hash type |
| `-a <0\|1\|3\|6\|7>` | hashcat | Attack mode: wordlist, combination, mask, hybrid wordlist+mask, hybrid mask+wordlist |
| `-r <file>` | hashcat | Rule file (repeatable) |
| `--username` | hashcat | Ignore a `name:` prefix on each line |
| `--show` | hashcat | Print already cracked hashes from the potfile |
| `--hash-info`, `--identify`, `-b` | hashcat | Mode details, guess the mode, benchmark |
| `--force` | hashcat | Ignore warnings (used throughout the notes; it hides driver problems and should not be routine) |
| `--wordlist=<file>`, `--rules[=<set>]`, `--format=<name>` | John | Wordlist, rules, force a format |
| `-f <file>`, `-w <wordlist>` | pdfcrack | Input file and wordlist |

## Common mistakes

- Trusting a mode from a format alone: MD5 and NTLM look identical.
- Feeding `*2john` output straight to hashcat with the file-name prefix
  still attached.
- Using mode 13600 for a classic ZIP archive.
- Assuming `$6$` on current Debian or Ubuntu systems, which use yescrypt.
- Cracking Domain Cached Credentials as NTLM (mode 1000). DCC2 is mode 2100,
  is salted with the user name and is deliberately slow (see
  [Windows credential stores](windows-credential-stores.md#cached-domain-credentials)).
- Adding `--force` to every command, which can hide wrong results.
- Uploading client hashes to online lookup services.

## Detection opportunities

Cracking itself happens offline and cannot be detected. Detection belongs to
the step that obtained the hash:

- Reads of `/etc/shadow` by unexpected processes (auditd watch on the file).
- Access to SAM, SECURITY and NTDS.dit, LSASS memory and shadow copies
  (see [Windows credential stores](windows-credential-stores.md)).
- Kerberos service ticket requests with RC4 encryption (4769 with ticket
  encryption type `0x17`), the usual precursor to Kerberoasting.
- Copies of `.kdbx`, `.ppk` and private key files from user profiles or
  shares (file access auditing, DLP).

## Mitigation

- Store passwords with a slow, salted function: yescrypt, bcrypt, scrypt or
  Argon2 on Linux and in applications (OWASP Password Storage Cheat Sheet).
- Require long passphrases and block common and breached passwords rather
  than relying on complexity rules (NIST SP 800-63B).
- Give service accounts long random passwords or use group managed service
  accounts, and disable RC4 for Kerberos where possible.
- Protect hash stores: LSA protection, Credential Guard, restricted access
  to backups and domain controller disks, file permissions on
  `/etc/shadow`.
- Use strong master passwords and key files for password managers, and
  passphrases on SSH keys.
