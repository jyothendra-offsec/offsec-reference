---
title: Linux users and passwords
description: The /etc/passwd and /etc/shadow formats, the password hash schemes Linux uses, why a writable passwd file or a readable shadow file leads to root, the source notes' openssl and hash-format errors, and how to audit account files.
class: sensitive
status: unverified
related:
  - linux-security/index
  - linux-security/sudo
  - linux-security/file-permissions
  - credentials/password-cracking
  - credentials/credential-hunting
references:
  - man-passwd-5
  - man-shadow
  - man-crypt
  - attack-t1003-008
  - attack-t1136-001
  - attack-t1110-002
  - hashcat-example-hashes
  - john
  - cwe-732
  - cis-benchmarks
---

## Overview

Linux keeps account names, IDs and shells in `/etc/passwd`, which every user
can read, and password hashes in `/etc/shadow`, which only root (and on some
distributions the `shadow` group) can read. Two misconfigurations of these
files lead straight to root: a passwd file that ordinary users can write, and
a shadow file that they can read. The OSCP notes (8.4) and OSEP notes (10.2.4
to 10.2.7) cover both; the commands they give contain errors that are
corrected below.

## Purpose

- Understand the account file formats and hash schemes well enough to read
  them and spot tampering.
- Recognise when account files have unsafe permissions.
- Audit accounts with UID 0, empty passwords and weak hash schemes.

## Technical explanation

### /etc/passwd

Each line has seven colon-separated fields:
`name:password:UID:GID:comment:home:shell`. The second field is normally
`x`, meaning "the hash is in `/etc/shadow`". If it holds a crypt-style hash
instead, the system uses that hash and ignores shadow. The kernel and every
tool treat UID 0 as root regardless of the account's name.

That is why a world-writable `/etc/passwd` is equivalent to root: anyone who
can append a line can create a second account with UID 0 and a password hash
they generated, then switch to it with `su`. The notes generate the hash with
`openssl passwd` and append the line with `echo`. This is creating a local
account (ATT&CK T1136.001) and is not reproduced here; the defensive checks
below find both the permission problem and the extra UID 0 account.

### /etc/shadow

Each line holds the account name, the hash, and password-ageing fields. The
hash field uses the crypt(3) format `$id$[parameters$]salt$hash`:

| Prefix | Scheme | hashcat mode | Notes |
|---|---|---|---|
| `$1$` | MD5-crypt | 500 | Obsolete; still produced by `openssl passwd` without options |
| `$5$` | SHA-256-crypt | 7400 | |
| `$6$` | SHA-512-crypt | 1800 | Long-time default; `rounds=` may follow the prefix |
| `$y$` | yescrypt | | Default on Debian 11, Ubuntu 22.04, Fedora 35 and later |
| `$2b$`, `$2y$` | bcrypt | 3200 | Used by some distributions and many applications |
| `!` or `*` prefix | locked or no password | | The account cannot log in with a password |

A readable shadow file allows offline cracking (ATT&CK T1003.008 and
T1110.002) without generating a single failed login on the host. John the
Ripper's `unshadow` merges passwd and shadow into the format John expects, as
in OSEP 10.2.7; hashcat needs the hash field alone. Cracking itself is covered
in [Password cracking](../credentials/password-cracking.md). For schemes
hashcat does not list, John's `--format=crypt` uses the system's own crypt(3)
and so handles anything the host can verify, slowly.

### Corrections to the notes

- `openssl passwd Password123` produces an MD5-crypt hash (`$1$...`) with
  OpenSSL 3. The notes show a `$6$rounds=656000$...` SHA-512 hash as its
  output; that format is what Python's passlib generates by default, not
  OpenSSL. `openssl passwd -6` produces SHA-512-crypt, and `-5` SHA-256-crypt.
- The appended line in the notes starts with `echo"newroot:...` with no space
  after `echo`, which the shell treats as an unknown command.
- The hashcat example passes the whole `user:hash` line to mode 1800; hashcat
  expects only the hash unless `--username` is given.
- The same example hash appears in both the passwd and the shadow sections;
  it is sample output, not a credential, and is not reproduced here.

### Other account files

- `/etc/group` and `/etc/gshadow` hold group membership and group passwords.
  Write access to `/etc/group` lets a user add themselves to `sudo`, `disk`,
  `docker` or any other privileged group.
- `/etc/sudoers` and files under `/etc/sudoers.d/` define sudo rules; write
  access to any of them is root. See [sudo](sudo.md).
- Weak and reused passwords (OSCP 8.12) are covered in
  [Credential hunting](../credentials/credential-hunting.md#linux-files-and-histories).

## Relevant tools

| Tool | Use here |
|---|---|
| [John the Ripper](tool:john-the-ripper) | `unshadow` and offline cracking of crypt(3) hashes |
| [hashcat](tool:hashcat) | GPU cracking of the hash field (modes 500, 1800, 7400, 3200) |
| [OpenSSL](tool:openssl) | `openssl passwd` generates crypt hashes, for example for provisioning |

## Safe technical references

Permissions and owners of the account files. Expected values are
`644 root:root` for passwd and group, and `640` or `600` (owner root, group
root or shadow) for shadow and gshadow:

```bash class=assessment
stat -c '%a %U:%G %n' /etc/passwd /etc/group /etc/shadow /etc/gshadow
```

Accounts with UID 0. On a standard system only `root` should be listed:

```bash class=defensive
awk -F: '$3 == 0 { print $1 }' /etc/passwd
```

Accounts whose password field in passwd is not `x`, meaning the hash or an
empty password is stored in the world-readable file:

```bash class=defensive
awk -F: '$2 != "x" { print $1 }' /etc/passwd
```

Consistency check of passwd and shadow without changing anything (root):

```bash class=defensive
sudo pwck -r
```

The hash scheme used by each account, without printing any hash (root):

```bash class=defensive
sudo awk -F: '$2 ~ /^\$/ { split($2, f, "$"); print $1, f[2] }' /etc/shadow
```

Accounts with an empty password field in shadow (root):

```bash class=defensive
sudo awk -F: '$2 == "" { print $1 }' /etc/shadow
```

## Important parameters

| Option | Command | Meaning |
|---|---|---|
| `-1`, `-5`, `-6` | `openssl passwd` | MD5-crypt, SHA-256-crypt, SHA-512-crypt (no option means MD5-crypt in OpenSSL 3) |
| `-salt <salt>` | `openssl passwd` | Use a fixed salt instead of a random one |
| `-r` | `pwck` | Read-only: report problems, change nothing |
| `-m 500`, `-m 1800`, `-m 7400`, `-m 3200` | `hashcat` | MD5-crypt, SHA-512-crypt, SHA-256-crypt, bcrypt |
| `--username` | `hashcat` | Accept `user:hash` lines and ignore the user part |
| `--format=crypt` | `john` | Use the system crypt(3), for schemes John has no native format for |
| `--show` | `john`, `hashcat` | Print already cracked hashes from the pot file |

## Common mistakes

- Expecting `openssl passwd` to produce a SHA-512 hash by default.
- Assuming a `$y$` hash can be cracked as quickly as `$1$` or `$6$`: yescrypt
  is deliberately expensive.
- Forgetting the `x` placeholder rule: a passwd line with an empty password
  field allows login without a password where PAM permits it (`nullok`).
- Treating the account name `root` as special; tools and the kernel only care
  about UID 0.
- Leaving test accounts or extra UID 0 entries behind after an assessment.
  Record every change you make to a host and revert it.

## Detection opportunities

- File integrity monitoring or auditd watches on `/etc/passwd`,
  `/etc/shadow`, `/etc/group`, `/etc/gshadow` and `/etc/sudoers*` (writes and
  attribute changes, `-p wa`), and reads of `/etc/shadow` by anything other
  than login services.
- A second account with UID 0, or a passwd entry whose password field is not
  `x`.
- `su` to a newly created account in the authentication log
  (`/var/log/auth.log`, `/var/log/secure` or the journal).
- Copies of shadow or `unshadow` output in `/tmp` and home directories.

## Mitigation

- Keep the account files at their distribution defaults (`644` passwd and
  group, `640`/`600` shadow and gshadow, owned by root) and alert on changes.
- Use the distribution's default modern hash (yescrypt or SHA-512-crypt with
  a high round count) and rehash old `$1$` entries by forcing password
  changes.
- Lock unused accounts (`passwd -l`, or `usermod -L`) and remove empty
  passwords; remove `nullok` from PAM configuration where it is not needed.
- Enforce password length and history through PAM (`pam_pwquality`), and
  prefer key- or certificate-based SSH login for administrators.
