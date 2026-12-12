---
title: DevOps tooling (Ansible and Artifactory)
description: Why configuration-management and artifact-repository servers are high-value targets, where Ansible keeps inventories, playbooks and vault files and how vault secrets leak, where JFrog Artifactory keeps its user database and backups, the source notes' hashcat and vault command errors, and how to protect both.
class: sensitive
status: unverified
related:
  - linux-security/index
  - linux-security/ssh-security
  - credentials/credential-hunting
  - credentials/password-cracking
references:
  - ansible-vault
  - attack-t1552-001
  - attack-t1072
  - hashcat-example-hashes
  - cwe-522
  - cwe-798
  - nist-800-63b
---

## Overview

Automation servers hold credentials for many other systems by design. An
Ansible control node can run commands as root on every host in its
inventory; an artifact repository such as JFrog Artifactory stores the
packages that builds and deployments pull, and the accounts that publish
them. The OSEP notes (10.3.7 and 10.3.8) cover finding Ansible inventories,
plaintext secrets and vault files, and recovering Artifactory password hashes
from backups and its embedded database.

## Purpose

- Know where these tools keep the information an attacker looks for, so it
  can be protected and monitored.
- Understand how Ansible Vault and Artifactory protect secrets, and the
  limits of that protection.

## Technical explanation

### Ansible

Ansible connects from a control node to managed nodes over SSH and runs
modules there, usually escalating with `become` (sudo). On the control node:

- `/etc/ansible/hosts` (or an inventory named in `ansible.cfg`) lists the
  managed nodes and groups, and may hold connection variables such as
  `ansible_user`, `ansible_password` or `ansible_become_password`.
- Playbooks (the notes' example is under `/opt/playbooks/`) describe what to
  run. Credentials typed directly into tasks, such as a database password in
  a `command:` line, are plaintext to anyone who can read the file.
- The SSH key the control node uses, and the account it logs in as, usually
  have sudo on every managed node. Access to that account means running
  commands across the inventory (ATT&CK T1072), which is what the notes'
  "execute commands on node servers" refers to.

On managed nodes, Ansible modules log their invocation, including
arguments, to syslog or the journal unless a task sets `no_log: true`. The
notes search `/var/log/syslog` for this reason: secrets passed to modules
can appear there.

**Ansible Vault** encrypts a whole file or a single variable with AES-256,
using a key derived from a vault password. A vault-encrypted file starts with
`$ANSIBLE_VAULT;1.1;AES256` (or `1.2` with a vault ID). The encryption is
sound, but a copied vault file can be attacked offline: `ansible2john`
converts it into a hash for John the Ripper or hashcat (mode 16900), and a
weak vault password falls quickly. The notes do this, then decrypt with
`ansible-vault`.

Corrections to the notes' commands:

- `hashcat --wordlist=<file> ...` is not hashcat syntax; hashcat takes the
  wordlist as a positional argument after the hash file, and `--wordlist` is
  a John the Ripper option. `--hash-type=16900` is valid (the long form of
  `-m 16900`). The notes also add `--force`, which hides hashcat's warnings
  about unsupported or unstable devices; it is not needed for this mode.
- The notes decrypt with `cat <file> | ansible-vault decrypt`; the documented
  forms are `ansible-vault view <file>` (print) and
  `ansible-vault decrypt <file>` (rewrite the file in plaintext), with the
  password from a prompt or `--vault-password-file`. Decrypting in place
  leaves the secret on disk unencrypted.

### JFrog Artifactory

Artifactory stores build artifacts and serves them to developers and
pipelines (the notes find it with `ps` and on port 8082, the JFrog Platform's
router port in version 7). Two places hold its user accounts:

- **Backups** under `/opt/jfrog/artifactory/var/backup/access/`
  (`access.backup.<timestamp>.json`) contain every user record, including
  bcrypt password hashes stored with a `bcrypt$` prefix. Removing the prefix
  gives a standard `$2a$` hash (hashcat mode 3200, deliberately slow).
- **The embedded Apache Derby database** of the Access service under
  `/opt/jfrog/artifactory/var/data/access/derby/`. The notes copy it, remove
  the lock files and open the copy with Derby's `ij` tool to read the
  `access_users` table. This needs root, or the account Artifactory runs as.

The notes' output includes user records, e-mail addresses and hashes from
the lab; they are not reproduced.

The notes also list "check existing files and user interactions" and
"deliver a malicious file (with user interaction)". Replacing or adding an
artifact that others download is a supply-chain attack on everyone who uses
the repository; it is named here for completeness and not described further.

## Relevant tools

| Tool | Use here |
|---|---|
| [ansible-vault](tool:ansible-vault) | Encrypts, views and rekeys vault files |
| [John the Ripper](tool:john-the-ripper) | `ansible2john` and offline cracking of vault passwords |
| [hashcat](tool:hashcat) | Mode 16900 (Ansible Vault) and 3200 (bcrypt) |
| [Gitleaks](tool:gitleaks) | Finds plaintext secrets in playbook repositories |

## Safe technical references

Ansible configuration and inventory on a control node:

```bash class=assessment
ls -la /etc/ansible/ 2>/dev/null; ansible --version 2>/dev/null | head -n 3
```

Vault-encrypted files under a playbook directory (names only):

```bash class=assessment
grep -rl '^\$ANSIBLE_VAULT' /etc/ansible <playbook-dir> 2>/dev/null
```

Playbook and inventory files that mention passwords in plaintext (file and
line number only, not the matching text):

```bash class=assessment
grep -rnI -iE 'password|passwd|_pass:' /etc/ansible <playbook-dir> 2>/dev/null | cut -d: -f1,2
```

Ansible module invocations logged on a managed node, to check for secrets
that should have been hidden with `no_log`:

```bash class=defensive
journalctl --since today | grep -i 'ansible.*invoked with' | head
```

Change a vault password after a suspected exposure:

```bash class=administration
ansible-vault rekey <file>
```

Whether Artifactory is running, and the permissions of its data and backup
directories:

```bash class=assessment
ps -eo user,pid,args | grep -i '[a]rtifactory'
```

```bash class=assessment
ls -ld /opt/jfrog/artifactory/var/backup /opt/jfrog/artifactory/var/data 2>/dev/null
```

## Important parameters

| Option | Command | Meaning |
|---|---|---|
| `view`, `decrypt`, `encrypt`, `rekey` | `ansible-vault` | Print, decrypt in place, encrypt, change password |
| `--vault-password-file <file>` | `ansible-vault`, `ansible-playbook` | Read the vault password from a file or script |
| `no_log: true` | Ansible task | Do not log the task's arguments or results |
| `-m 16900` | `hashcat` | Ansible Vault |
| `-m 3200` | `hashcat` | bcrypt (`$2a$`, `$2b$`, `$2y$`) |
| `--wordlist=<file>` | `john` | Wordlist mode (John only) |

## Common mistakes

- Using hashcat with John's `--wordlist` syntax.
- Decrypting a vault in place to read it and leaving it decrypted.
- Treating Ansible Vault as protection against someone who has the vault
  password file, which is often stored next to the playbooks.
- Forgetting the logs: module arguments on managed nodes, and Artifactory
  backups, keep secrets long after the source is fixed.
- Copying an application's live database without removing a copy of the
  data afterwards.

## Detection opportunities

- Reads of vault files, vault password files and inventory files by accounts
  other than the automation account.
- Ansible runs from unexpected control nodes or outside change windows
  (SSH logins by the automation account, `ansible-*` entries in managed
  nodes' logs).
- Access to `/opt/jfrog/artifactory/var/backup` and `var/data/access/derby`
  by anything other than the Artifactory service; copies of the Derby
  database elsewhere on disk.
- Artifactory audit and access logs: new artifacts or changed checksums in
  release repositories, and logins from new addresses.

## Mitigation

- Keep secrets out of playbooks and inventories; use Ansible Vault with long
  random passwords held in a secrets manager, or a lookup plugin that
  fetches secrets at run time.
- Set `no_log: true` on tasks that handle secrets.
- Limit who can log in to the control node, and give the automation account
  only the sudo rights it needs on managed nodes.
- Restrict Artifactory's data and backup directories to its service account,
  encrypt and move backups off the host, use SSO with MFA, and require signed
  artifacts or checksum verification in pipelines.
