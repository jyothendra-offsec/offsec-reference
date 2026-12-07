---
title: SUID, SGID and file capabilities
description: How setuid and setgid programs and Linux file capabilities grant privileges, how to list and baseline them, why custom setuid binaries and dangerous capabilities lead to root, the source notes' capability table with its errors corrected, and how to detect and remove unnecessary privilege.
class: sensitive
status: unverified
origin: privilege-escalation/linux-privesc.md §4, §5, §14
related:
  - linux-security/index
  - linux-security/sudo
  - linux-security/shared-libraries
  - linux-security/scheduled-tasks-and-scripts
  - linux-security/containers
  - linux-security/kernel-vulnerabilities
references:
  - man-capabilities
  - man-getcap
  - man-find
  - man-chmod
  - man-proc
  - man-mount
  - gtfobins
  - attack-t1548-001
  - cwe-250
  - cwe-426
  - cis-benchmarks
---

## Overview

A program file with the **setuid** bit runs with the privileges of the
file's owner instead of the user who started it; **setgid** does the same for
the file's group. Root-owned setuid programs such as `passwd`, `su` and
`sudo` exist so that ordinary users can do specific privileged things.
**File capabilities** split root's power into about forty separate
privileges and attach some of them to a program file instead. In both cases,
if the program can be made to do more than intended, the extra privilege
comes with it. The notes cover this in OSCP 8.5 and 8.16 and OSEP 10.2.8 to
10.2.10.

## Purpose

- List setuid, setgid and capability-bearing files and know which are
  expected.
- Judge whether a program with elevated privileges is dangerous.
- Keep a baseline so that new privileged files stand out.

## Technical explanation

### Setuid and setgid

When a setuid file is executed, the process's effective user ID becomes the
file owner's. `/proc/<pid>/status` shows four IDs on the `Uid:` line: real,
effective, saved and file-system. The notes check this with
`ps u -C <name>` to find the process and `grep Uid /proc/<pid>/status` to
read the IDs.

A setuid-root program is dangerous when it can be made to run another
program, read or write a file you choose, or load code you control. Three
patterns from the notes:

- **Standard programs with the bit set.** `find`, `vim`, `bash`, `python`
  and similar should never be setuid. GTFOBins lists which binaries expose a
  shell or file access when setuid. The notes' `find ... -exec /bin/bash -p`
  example works because `bash` normally drops the effective user ID at
  startup when it differs from the real one, and `-p` tells it not to.
- **Custom setuid binaries.** In-house tools are reviewed less. The notes
  inspect them with `strings` (the program names and paths it contains) and
  `ltrace` (the library calls it makes). If the program calls another program
  by name, through `system()` or `popen()`, the shell searches `PATH`, which
  the caller controls; putting a directory you own first in `PATH` makes the
  setuid program run your file instead (ATT&CK T1574.007, CWE-426). Tracing a
  setuid program with `ltrace` or `strace` as an ordinary user drops its
  privileges, so the trace shows what it does, not a privileged run.
- **Writable setuid files.** The notes suggest modifying a setuid binary you
  can write to. On Linux, when a process without `CAP_FSETID` writes to a
  setuid or setgid file, the kernel clears those bits, so the modified file
  loses its privilege. What does matter is a writable **directory** that
  holds a setuid file or a program it calls, because files can then be
  replaced.

Corrections to the notes:

- The notes call the group variant "GUID". It is **SGID** (set group ID);
  GUID usually means a globally unique identifier.
- The notes search cron directories for setuid scripts. Linux ignores the
  setuid and setgid bits on interpreted scripts (files starting with `#!`),
  so those bits on a script have no effect. What matters for scripts is who
  runs them and who can write them; see
  [Scheduled tasks and scripts](scheduled-tasks-and-scripts.md).
- `ls -l $(find / -perm -4000 ...)` breaks on file names that contain spaces;
  `find ... -exec ls -l {} +` or `-printf` does not.

### File capabilities

`getcap -r /` lists every file with capabilities. Each entry shows the
capability names and flags: `e` (effective), `p` (permitted) and `i`
(inheritable), as in `cap_net_raw=ep`. Setting or removing them needs root
(`setcap`, `setcap -r`). A running process's capabilities are on the
`CapPrm:` and `CapEff:` lines of `/proc/<pid>/status` as hexadecimal masks;
`capsh --decode=<mask>` turns a mask into names.

The capability table from the notes (OSCP 8.5.4), with corrections:

| Capability | What it allows | Why it matters |
|---|---|---|
| `CAP_AUDIT_CONTROL` | Enable or disable kernel auditing; change audit rules | Turning off or editing audit rules hides activity |
| `CAP_AUDIT_WRITE` | Write records to the kernel audit log | Forged audit records |
| `CAP_BLOCK_SUSPEND` | Use features that block system suspend | Low impact; listed for completeness |
| `CAP_CHOWN` | Change the owner and group of any file | Take ownership of `/etc/shadow` or `/etc/sudoers`, then edit them: root |
| `CAP_DAC_OVERRIDE` | Bypass read, write and execute permission checks | Write any file, for example `/etc/passwd`: root |
| `CAP_DAC_READ_SEARCH` | Bypass read permission on files and directories; use `open_by_handle_at` | Read `/etc/shadow` and private keys; `open_by_handle_at` has been used to escape containers |
| `CAP_FOWNER` | Bypass checks that require owning the file (`chmod`, `utime`, and others) | `chmod` any file, including adding the setuid bit to a copy of a shell |
| `CAP_IPC_LOCK` | Lock memory (`mlock`) and allocate huge pages | Low impact; listed for completeness |
| `CAP_KILL` | Send signals to any process | Stop security agents and services |
| `CAP_MAC_ADMIN` | Change mandatory access control configuration (SELinux, AppArmor, Smack) | Weakens or disables the MAC policy |
| `CAP_NET_BIND_SERVICE` | Bind to ports below 1024 | Low impact; lets a service impersonate a well-known port |
| `CAP_NET_RAW` | Use raw and packet sockets | Sniff traffic on the host and craft packets |
| `CAP_SETGID` | Set arbitrary group IDs | Join any group, for example `shadow`, `disk` or `docker` |
| `CAP_SETPCAP` | Add capabilities from its bounding set to its own inheritable set; drop from the bounding set; change securebits | The notes' "transfer capabilities to other processes" describes kernels without file-capability support; on current kernels it affects the process itself |
| `CAP_SETUID` | Set arbitrary user IDs | Become UID 0: root. An interpreter with this capability is equivalent to setuid root |

Capabilities that the notes' table omits but the earlier repository page
named, and which are as dangerous as root:

| Capability | Why it matters |
|---|---|
| `CAP_SYS_ADMIN` | A catch-all: mounting file systems, many namespace and device operations; the usual container-escape capability |
| `CAP_SYS_PTRACE` | Attach to and inject into any process, including root's |
| `CAP_SYS_MODULE` | Load kernel modules: arbitrary kernel code |
| `CAP_SYS_RAWIO` | Raw I/O to devices and I/O ports |
| `CAP_SETFCAP` | Set capabilities on any file, including `CAP_SETUID` on a shell copy |

The earlier repository page also gave one-line commands that turn
`cap_setuid` on Python or Perl into a root shell; GTFOBins documents the same
under "Capabilities". They are not reproduced.

## Relevant tools

| Tool | Use here |
|---|---|
| [getcap](tool:getcap) | List file capabilities; `setcap` sets and removes them |
| [GTFOBins](tool:gtfobins) | Which binaries are dangerous with the setuid bit or a capability |
| [SUID3NUM](tool:suid3num) | Lists setuid binaries and separates default ones from unusual ones |
| [strings](tool:strings) | Printable strings in a binary: called programs, paths, messages |
| [strace](tool:strace) | System calls of a program, including files and programs it looks for (`ltrace` for library calls) |
| [linPEAS](tool:linpeas) | Flags unusual setuid files and dangerous capabilities |

## Safe technical references

setuid and setgid files on local file systems, with mode, owner and group,
sorted by path. Save the output as a baseline and compare it later:

```bash class=assessment
find / -xdev \( -perm -4000 -o -perm -2000 \) -type f -printf '%m %u:%g %p\n' 2>/dev/null | sort -k3
```

The notes' forms, setuid only and setgid only:

```bash class=assessment
find / -perm -u=s -type f 2>/dev/null
```

```bash class=assessment
find / -perm -g=s -type f 2>/dev/null
```

Files with capabilities:

```bash class=assessment
getcap -r / 2>/dev/null
```

The user IDs and capabilities of a running process, and the capability names
for a mask:

```bash class=assessment
grep -E '^(Uid|Gid|CapPrm|CapEff):' /proc/<pid>/status
```

```bash class=assessment
capsh --decode=<mask>
```

Programs and paths that a custom setuid binary refers to:

```bash class=assessment
strings -n 6 <binary> | grep -E '^/|system|exec|popen'
```

Which package a privileged file belongs to; a file that no package owns
deserves a closer look:

```bash class=assessment
dpkg -S <path>
```

```bash class=assessment
rpm -qf <path>
```

Check installed package files, including modes, against the package database
(root):

```bash class=defensive
sudo dpkg --verify
```

```bash class=defensive
sudo rpm -Va
```

Remove an unneeded setuid bit or capability (root):

```bash class=administration
sudo chmod u-s <path>
```

```bash class=administration
sudo setcap -r <path>
```

Mount options that ignore setuid bits on a file system, here for `/tmp`
(look for `nosuid`):

```bash class=assessment
findmnt -no OPTIONS /tmp
```

## Important parameters

| Option | Command | Meaning |
|---|---|---|
| `-perm -4000` / `-perm -u=s` | `find` | setuid bit set |
| `-perm -2000` / `-perm -g=s` | `find` | setgid bit set |
| `-xdev` | `find` | Stay on one file system (skips `/proc` and network mounts) |
| `-printf '%m %u:%g %p\n'` | `find` | Octal mode, owner, group and path |
| `-r` | `getcap`, `setcap` | Recurse (getcap); remove all capabilities (setcap) |
| `=eip`, `+ep` | `setcap` | Set capability flags: effective, inheritable, permitted |
| `-p` | `bash` | Privileged mode: do not drop the effective user ID |
| `--decode=<mask>` | `capsh` | Print capability names for a hexadecimal mask |
| `nosuid` | mount option | Ignore setuid and setgid bits on the file system |

## Common mistakes

- Comparing the setuid list against memory instead of a baseline taken from a
  clean installation of the same distribution release.
- Treating every unusual setuid binary as exploitable; check what it does
  first, and whether it is the version with a known issue.
- Assuming a setuid script is dangerous because of the bit; the bit is
  ignored. The interpreter, the script's permissions and who runs it decide.
- Overlooking file capabilities because there is no setuid bit:
  `cap_setuid+ep` on an interpreter is as dangerous as setuid root.
- Running custom setuid binaries with test input on production hosts; they
  run as root.

## Detection opportunities

- New setuid, setgid or capability-bearing files compared with a baseline
  (scheduled `find` and `getcap` runs, file integrity monitoring, or package
  verification).
- auditd rules on `chmod`, `fchmodat`, `setxattr` (capabilities are stored in
  the `security.capability` extended attribute) and on `setcap` execution.
- Processes whose effective user is root while the parent belongs to an
  ordinary user, for example a root `bash -p`.
- Executions from `/tmp`, `/dev/shm` and home directories with an elevated
  effective user ID.

## Mitigation

- Remove the setuid bit from programs that do not need it, and do not set it
  on general-purpose programs or interpreters.
- Grant capabilities to services through systemd (`AmbientCapabilities=`,
  `CapabilityBoundingSet=`) rather than to files where possible, and never to
  interpreters.
- Mount `/tmp`, `/var/tmp`, `/dev/shm`, `/home` and removable media with
  `nosuid` (and `nodev`, and `noexec` where it does not break software).
- In custom privileged programs, call other programs by absolute path, reset
  `PATH` and the environment, and avoid `system()`.
- Keep a baseline of privileged files and review changes after each update.
