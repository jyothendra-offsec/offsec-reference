---
title: sudo
description: How sudoers rules grant root, why many allowed programs amount to a root shell, the env_keep and LD_PRELOAD misconfiguration, the sudo vulnerabilities worth checking by version (Baron Samedit, Runas -1, sudoedit EDITOR), cached credentials, and how to audit sudoers.
class: sensitive
status: unverified
origin: privilege-escalation/linux-privesc.md §3, §14
related:
  - linux-security/index
  - linux-security/suid-and-capabilities
  - linux-security/shared-libraries
  - linux-security/kernel-vulnerabilities
  - linux-security/users-and-passwords
references:
  - man-sudoers
  - sudo-security
  - gtfobins
  - attack-t1548-003
  - nvd-cve-2021-3156
  - qualys-baron-samedit
  - nvd-cve-2019-14287
  - nvd-cve-2023-22809
  - kernel-yama
  - cwe-250
---

## Overview

`sudo` runs commands as another user, normally root, according to rules in
`/etc/sudoers` and `/etc/sudoers.d/`. It is the most common quick win in Linux
privilege escalation because rules are often broader than intended: a rule
that allows one editor, pager, interpreter or archive tool usually allows a
root shell, because those programs can run other programs. The notes (OSCP
8.6, OSEP 10.2.2 and the earlier repository page) cover listing rules,
switching user, GTFOBins and three sudo CVEs.

## Purpose

- Read and interpret the rules that apply to an account.
- Recognise rules and settings that are equivalent to full root access.
- Check the installed sudo version against known vulnerabilities without
  triggering them.
- Audit and tighten sudoers on systems you administer.

## Technical explanation

### Reading the rules

`sudo -l` lists the rules for the current user. It asks for the user's
password unless a rule is `NOPASSWD` or a cached credential is still valid.
A rule reads `user host = (runas-user:runas-group) [tags] command`:

- `(ALL : ALL) ALL` allows any command as any user: full root.
- `NOPASSWD:` means no password prompt for that command.
- A command with no arguments listed allows any arguments; `""` as the
  argument list allows none.
- `!command` exclusions are easy to bypass (a copy or symlink of the program
  under another name) and are not a security boundary.

The notes' "execute as other users" commands (OSEP 10.2.2) are ordinary
administration: `sudo su -` and `su - <user>` open a login shell as root or
another user. `sudo -i` and `sudo -u <user> -i` do the same in one step and
are logged by sudo with the target user.

### Programs that escape to a shell

Many programs can start a shell, run a command, or read and write arbitrary
files: editors, pagers, `find`, `awk`, interpreters, archive and package
tools. If sudo lets you run one of them as root, it lets you run anything as
root. GTFOBins catalogues which functions each binary exposes under sudo. The
earlier repository page listed one-line escapes for `vim`, `find`, `awk`,
`less`, `nmap`, `env`, `python3` and `perl`; they are not reproduced. The
point for defenders is the same: grant a specific script with fixed
arguments, not a general-purpose program.

### Environment variables: env_reset and env_keep

By default sudo resets the environment (`env_reset`) and removes dangerous
variables such as `LD_PRELOAD` and `LD_LIBRARY_PATH`. If sudoers keeps them
(`Defaults env_keep += "LD_PRELOAD"`), any allowed command becomes a root
shell: the dynamic linker loads a library of the caller's choosing into the
root process before the command runs. The program started by sudo is not in
the linker's secure-execution mode, because its real and effective user IDs
are both root. See [Shared libraries](shared-libraries.md).

`SETENV:` tags and `Defaults !env_reset` have the same effect, and a
`secure_path` that includes a user-writable directory lets a user substitute
any program the allowed command calls by name.

### sudo vulnerabilities to check by version

| CVE | Name | Affected | Fixed in | What it allows |
|---|---|---|---|---|
| CVE-2021-3156 | Baron Samedit | 1.7.7 to 1.7.10p9, 1.8.2 to 1.8.31p2, 1.9.0 to 1.9.5p1 | 1.9.5p2 | Heap overflow when unescaping arguments in `sudoedit -s` mode; any local user to root, no sudoers rule needed |
| CVE-2019-14287 | Runas user ID -1 | Before 1.8.28 | 1.8.28 | A rule such as `(ALL, !root)` could be bypassed by asking for user ID `-1` (or `4294967295`), which sudo resolved to 0 |
| CVE-2023-22809 | sudoedit `EDITOR` | 1.8.0 to 1.9.12p1 | 1.9.12p2 | Extra arguments after `--` in `SUDO_EDITOR`, `VISUAL` or `EDITOR` let a user allowed to `sudoedit` one file edit any file |

Distributions back-port fixes without changing the upstream version number,
so check the distribution's advisory for the package version as well as
`sudo -V`.

For Baron Samedit, Qualys published a check that does not trigger the
overflow: as an ordinary user, run `sudoedit -s /`. A vulnerable sudo answers
with an error that starts with `sudoedit:`; a patched one prints its usage
text. The earlier repository page used a long run of backslash-escaped
characters and treated a segmentation fault as the sign of a vulnerable
version. That test corrupts the heap of a setuid-root program; use the
Qualys check instead.

### Cached credentials

After a successful authentication sudo records a timestamp, and further sudo
commands from the same terminal do not ask for a password until it expires
(`timestamp_timeout`, five minutes by default). `sudo -n true` reports whether
a valid timestamp exists without prompting. The earlier repository page
mentions reusing another session's timestamp by injecting into a process that
holds it; that needs `ptrace` access to the process, which the Yama
`ptrace_scope` setting of `1` or higher prevents for unrelated processes.

## Relevant tools

| Tool | Use here |
|---|---|
| [GTFOBins](tool:gtfobins) | Which allowed programs expose a shell, file read or file write under sudo |
| [sudo_killer](tool:sudo_killer) | Script that checks sudo rules and version against known issues |
| [linPEAS](tool:linpeas) | Highlights dangerous sudo rules and versions |

## Safe technical references

Rules for the current user, and the same in sudoers syntax:

```bash class=assessment
sudo -l
```

```bash class=assessment
sudo -ll
```

Whether a cached sudo credential exists, without a password prompt:

```bash class=assessment
sudo -n true 2>/dev/null && echo "sudo available without a password"
```

Installed sudo version (the first line):

```bash class=assessment
sudo -V | head -n 1
```

Baron Samedit check from the Qualys advisory. `usage:` means patched;
`sudoedit:` means vulnerable:

```bash class=assessment
sudoedit -s /
```

Audit sudoers for rules and settings that grant broad access (root):

```bash class=defensive
sudo grep -rnE 'NOPASSWD|SETENV|env_keep|!env_reset|secure_path|ALL *= *\(ALL' /etc/sudoers /etc/sudoers.d/
```

Validate sudoers syntax after a change:

```bash class=administration
sudo visudo -c
```

Recent sudo use from the journal:

```bash class=defensive
journalctl _COMM=sudo --since today
```

The Yama ptrace setting (`1` or higher blocks attaching to unrelated
processes):

```bash class=assessment
cat /proc/sys/kernel/yama/ptrace_scope
```

## Important parameters

| Option or setting | Where | Meaning |
|---|---|---|
| `-l`, `-ll` | `sudo` | List allowed commands; long format |
| `-n` | `sudo` | Non-interactive: fail instead of prompting for a password |
| `-u <user>`, `-i` | `sudo` | Run as another user; run a login shell |
| `-V` | `sudo` | Print the version (and, as root, compile-time defaults) |
| `-c` | `visudo` | Check syntax only |
| `NOPASSWD:`, `SETENV:` | sudoers | No password for this rule; let the caller set environment variables |
| `env_reset`, `env_keep` | sudoers | Reset the environment; variables to keep despite the reset |
| `secure_path` | sudoers | The `PATH` used for commands run through sudo |
| `timestamp_timeout` | sudoers | Minutes a cached authentication stays valid (default 5) |
| `use_pty`, `log_output` | sudoers | Run commands in a pseudo-terminal; record their output |

## Common mistakes

- Granting an editor, pager, interpreter or `find` "only for one file":
  the program can open a shell or any other file.
- Relying on `!` exclusions in a rule.
- Adding `LD_PRELOAD`, `LD_LIBRARY_PATH` or `PYTHONPATH` to `env_keep` for
  convenience.
- Testing for Baron Samedit by crashing sudo.
- Reading `sudo -V` as proof of vulnerability on a distribution that
  back-ports fixes.
- Editing `/etc/sudoers` without `visudo`: a syntax error can lock every
  administrator out of sudo.

## Detection opportunities

- sudo logs every command it runs, and every denied attempt, to syslog or the
  journal (`journalctl _COMM=sudo`); `log_output` adds session recordings.
- Root shells (`sh`, `bash`) whose parent is an editor, pager, `find` or an
  interpreter started by sudo.
- `sudoedit` invocations with unusual arguments, and `SUDO_EDITOR` or
  `EDITOR` values that contain `--`.
- Writes to `/etc/sudoers` and `/etc/sudoers.d/` (auditd `-w ... -p wa`).

## Mitigation

- Grant specific scripts with fixed arguments, owned by root and not writable
  by anyone else; avoid `ALL` and general-purpose programs.
- Keep `env_reset` and the default `env_keep` list; never keep linker or
  interpreter search variables.
- Use a `secure_path` with root-owned directories only.
- Keep sudo patched, and check the distribution advisory for each CVE.
- Set `kernel.yama.ptrace_scope` to 1 or higher, and keep
  `timestamp_timeout` short on administrative hosts.
- Enable `use_pty` and `log_output`, and forward sudo logs off the host.
