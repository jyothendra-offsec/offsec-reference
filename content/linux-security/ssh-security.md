---
title: SSH keys, agents and session hijacking
description: How SSH private keys, authorized_keys, ControlMaster sockets and agent forwarding let one compromised account reach other hosts, the source notes' commands with their errors corrected, and how to audit keys, sockets and server settings on hosts you administer.
class: sensitive
status: unverified
origin: privilege-escalation/linux-privesc.md §14
related:
  - linux-security/index
  - linux-security/kerberos-on-linux
  - credentials/credential-hunting
  - credentials/password-cracking
  - tunneling-and-pivoting/ssh
  - post-exploitation/persistence
references:
  - openssh-ssh
  - openssh-ssh-config
  - openssh-sshd-config
  - openssh-sshd
  - openssh-ssh-keygen
  - openssh-ssh-agent
  - openssh-ssh-add
  - openbsd-tmux
  - attack-t1552-004
  - attack-t1098-004
  - attack-t1563-001
  - attack-t1021-004
---

## Overview

SSH is how administrators and automation move between Linux hosts, so a
compromised account often holds a way onward: an unencrypted private key, a
key loaded into a running agent, or an open multiplexed connection. Write
access to an account's `~/.ssh/authorized_keys` grants a login that survives
password changes. The OSEP notes (10.3.2 to 10.3.6) cover key theft and
cracking, `authorized_keys` persistence, ControlMaster hijacking and agent
forwarding; the earlier repository page adds tmux and screen sessions.

## Purpose

- Know where SSH credentials and live sessions exist on a host, and who can
  reach them.
- Understand how ControlMaster and agent forwarding are abused, so that
  their use can be limited.
- Audit keys, `authorized_keys` files and server settings.

## Technical explanation

### Private keys

User keys live in `~/.ssh/` as `id_rsa`, `id_ecdsa` or `id_ed25519` (with a
`.pub` public half), but keys for automation are often stored elsewhere with
other names. A key without a passphrase is usable by anyone who can read the
file (ATT&CK T1552.004). A passphrase-protected key can be attacked offline:
`ssh2john` converts it into a hash for John the Ripper, as the notes do; see
[Password cracking](../credentials/password-cracking.md). `known_hosts` and
the shell history show where a key is used, unless `HashKnownHosts` is on.

The notes' search, `find /home/ -name "id_rsa"`, misses Ed25519 and ECDSA
keys, keys with other names and keys outside home directories. The output it
shows includes real lab user names and paths, which are not reproduced. For a
complete search, look for the private-key header rather than the file name;
see [Credential hunting](../credentials/credential-hunting.md#safe-technical-references).

The notes generate a key pair with `ssh-keygen` and show RSA output; since
OpenSSH 9.5, `ssh-keygen` creates Ed25519 keys by default.

### authorized_keys

Each line of `~/.ssh/authorized_keys` is a public key that may log in as that
account, optionally restricted with options such as `from=`, `command=`,
`no-port-forwarding` or `restrict`. Adding a key (OSEP 10.3.4) is a
persistence technique (ATT&CK T1098.004): it keeps working after the
account's password is changed. The notes' example appends a key to a named
user's file; it is not reproduced. `sshd` ignores the file if it or the
`.ssh` directory is writable by others (`StrictModes yes`, the default).

### ControlMaster socket hijacking

OpenSSH can multiplex several sessions over one connection. With
`ControlMaster auto` and a `ControlPath` in `~/.ssh/config` or
`/etc/ssh/ssh_config`, the first `ssh` to a host creates a Unix socket, and
later `ssh` commands to the same host reuse the authenticated connection
without asking for a password or key. `ControlPersist` keeps the master
connection open after the first session ends. Anyone who can use that socket
(the same user, or root) gets a session on the remote host as that user
(ATT&CK T1563.001). The notes find sockets in `~/.ssh/controlmaster/` and pass
them to `ssh -S`; an attacker who can write to a user's `~/.ssh/config` can
also turn the feature on and wait.

The notes' root example names the socket
`/home/alice/.ssh/controlmaster\@alice@web03\:22`, which does not match the
`user@host:port` pattern of their own earlier example
(`<ControlPath directory>/kevin@web03:22`); the socket name comes from the
`ControlPath` setting, with `%r@%h:%p` as the usual pattern.

### Agent forwarding

`ssh-agent` holds decrypted private keys and signs authentication challenges
for clients that connect to its socket (named in `SSH_AUTH_SOCK`). With agent
forwarding (`ssh -A` or `ForwardAgent yes`), the intermediate host gets a
socket that relays signing requests back to the user's agent. Anyone on the
intermediate host who can use that socket, the same user or root, can
authenticate as the user to any host that accepts the user's keys, for as
long as the forwarded session is open, without ever seeing a key file. The
notes' "privileged user" example points `SSH_AUTH_SOCK` at another user's
socket under `/tmp/ssh-*/`. `ssh-add -l` against a socket lists which keys it
offers.

### tmux and screen sessions

The earlier repository page adds terminal multiplexers. A tmux server listens
on a socket under `/tmp/tmux-<uid>/` and a screen session under
`/run/screen/` or `/var/run/screen/`; anyone who can open the socket can
attach to the session and type into it. By default only the owner (and root)
can; screen's multi-user mode and loosened socket permissions widen that.

## Relevant tools

| Tool | Use here |
|---|---|
| [OpenSSH](tool:openssh) | `ssh`, `ssh-keygen`, `ssh-agent` and `ssh-add` |
| [John the Ripper](tool:john-the-ripper) | `ssh2john` and offline passphrase cracking |
| [linPEAS](tool:linpeas) | Finds keys, agent sockets and SSH configuration |

## Safe technical references

Private key files and agent sockets under home directories and `/tmp` (names
only):

```bash class=assessment
find /home /root /tmp -xdev \( -name 'id_*' ! -name '*.pub' -o -type s -path '*ssh*' \) 2>/dev/null
```

Whether a key of yours has a passphrase: this prints the public key only if
the private key opens with an empty passphrase:

```bash class=assessment
ssh-keygen -y -P '' -f <key-file> >/dev/null 2>&1 && echo "no passphrase" || echo "passphrase set or unreadable"
```

Fingerprints of every key in an `authorized_keys` file, to compare with your
key inventory:

```bash class=defensive
ssh-keygen -l -f <home>/.ssh/authorized_keys
```

All `authorized_keys` files and their permissions (root):

```bash class=defensive
sudo find / -xdev -name 'authorized_keys*' -printf '%m %u %p\n' 2>/dev/null
```

Client multiplexing and agent-forwarding settings in effect:

```bash class=assessment
grep -iE 'ControlMaster|ControlPath|ControlPersist|ForwardAgent' ~/.ssh/config /etc/ssh/ssh_config /etc/ssh/ssh_config.d/*.conf 2>/dev/null
```

Keys held by your own agent:

```bash class=administration
ssh-add -l
```

The SSH server's effective configuration for the settings on this page
(root):

```bash class=defensive
sudo sshd -T | grep -iE 'allowagentforwarding|allowtcpforwarding|authorizedkeysfile|permitrootlogin|passwordauthentication|strictmodes'
```

tmux and screen sockets on the host:

```bash class=assessment
ls -la /tmp/tmux-* /run/screen /var/run/screen 2>/dev/null
```

## Important parameters

| Option | Where | Meaning |
|---|---|---|
| `-i <key>` | `ssh` | Identity file to authenticate with |
| `-A`, `ForwardAgent` | `ssh`, `ssh_config` | Forward the agent to the remote host |
| `-J <jump-host>`, `ProxyJump` | `ssh`, `ssh_config` | Connect through a jump host without forwarding the agent |
| `-S <socket>`, `ControlPath` | `ssh`, `ssh_config` | Control socket to use or create |
| `ControlMaster`, `ControlPersist` | `ssh_config` | Enable multiplexing; keep the master open after the last session |
| `-y -P '' -f <key>` | `ssh-keygen` | Print the public key, using an empty passphrase |
| `-l -f <file>` | `ssh-keygen` | Fingerprint of each key in a file |
| `-c`, `-t <life>` | `ssh-add` | Confirm each use of the key; remove it after a lifetime |
| `AllowAgentForwarding`, `StrictModes` | `sshd_config` | Server-side agent forwarding; refuse keys with unsafe file permissions |
| `-T` | `sshd` | Print the effective server configuration |

## Common mistakes

- Searching only for `id_rsa`.
- Printing private keys to the terminal or notes during an assessment;
  record the path and handle any copy under the engagement's data rules.
- Leaving an added `authorized_keys` entry behind after a test.
- Using agent forwarding to reach hosts behind a bastion; `ProxyJump` does
  the same without exposing the agent.
- Assuming ControlMaster is off because the user never configured it; check
  `/etc/ssh/ssh_config` and `ssh_config.d` as well.

## Detection opportunities

- Changes to `authorized_keys` files (auditd watches, file integrity
  monitoring), and keys that are not in the organisation's key inventory.
- Logins with a key from a host that does not normally connect, in the SSH
  server's authentication log (`Accepted publickey for ... from ...`).
- Processes other than a user's own shells opening that user's agent or
  control sockets; root processes setting `SSH_AUTH_SOCK` to another user's
  socket.
- New `ControlMaster` or `ForwardAgent` lines in user SSH configuration.
- Reads of private key files by processes other than `ssh` and backup tools.

## Mitigation

- Protect keys with passphrases, use hardware-backed keys (`ed25519-sk`) or
  SSH certificates with short lifetimes for administrators, and keep a key
  inventory.
- Disable agent forwarding on servers (`AllowAgentForwarding no`) and use
  `ProxyJump`; where forwarding is needed, load keys with `ssh-add -c`.
- Restrict `authorized_keys` entries with `from=` and `restrict`, or move
  them to a root-owned `AuthorizedKeysFile` location users cannot write.
- Keep `StrictModes yes`, `PermitRootLogin no` (or `prohibit-password`) and
  key-only authentication.
- Keep `ControlPersist` short where multiplexing is used, and place control
  sockets in directories only the user can access.
