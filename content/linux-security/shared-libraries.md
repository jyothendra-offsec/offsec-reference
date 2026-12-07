---
title: Shared libraries and the dynamic linker
description: How ld.so finds and loads shared libraries, why LD_PRELOAD, LD_LIBRARY_PATH, RPATH, RUNPATH, /etc/ld.so.preload and missing libraries can put attacker code in a privileged process, when secure-execution mode prevents it, the errors in the source notes' hijack code, and how to audit library loading.
class: sensitive
status: unverified
origin: privilege-escalation/linux-privesc.md §4, §14
related:
  - linux-security/index
  - linux-security/sudo
  - linux-security/suid-and-capabilities
  - linux-security/assessment-tools
  - defense-evasion/payloads-and-frameworks
references:
  - man-ld-so
  - man-sudoers
  - man-strace
  - man-proc
  - attack-t1574-006
  - cwe-426
  - cwe-427
  - kernel-yama
---

## Overview

Almost every Linux program is dynamically linked: when it starts, the dynamic
linker (`ld.so`) finds the shared libraries it needs, maps them into the
process and resolves the functions it calls. The search can be steered by
environment variables, by paths recorded in the program file, and by system
configuration. If any of these points to a file an attacker controls, the
attacker's code runs inside the process, with its privileges, before `main`
starts (ATT&CK T1574.006). The OSEP notes (10.1.10 and 10.1.11) give two
hijack libraries; the earlier repository page covers `LD_PRELOAD` through sudo
and missing libraries of setuid programs.

## Purpose

- Understand the linker's search order and which inputs an unprivileged user
  can influence.
- Know when the linker ignores those inputs (secure-execution mode).
- Audit programs, sudo rules and system configuration for library-loading
  weaknesses.

## Technical explanation

### Search order

For each library a program needs (the `NEEDED` entries in its dynamic
section), `ld.so` looks in this order:

1. Libraries listed in `LD_PRELOAD` and in `/etc/ld.so.preload` are loaded
   first, before the program's own dependencies, and their symbols take
   precedence.
2. If the program has a `DT_RPATH` entry and no `DT_RUNPATH`, the directories
   in `DT_RPATH`.
3. The directories in `LD_LIBRARY_PATH`.
4. The directories in `DT_RUNPATH`.
5. The cache `/etc/ld.so.cache`, built by `ldconfig` from `/etc/ld.so.conf`
   and `/etc/ld.so.conf.d/*.conf`.
6. The default directories (`/lib`, `/usr/lib` and their 64-bit variants).

Each of these is a place where a library could be substituted: a writable
directory in `RPATH`, `RUNPATH` or an `ld.so.conf.d` entry, a writable
`/etc/ld.so.preload`, or an environment variable that a privileged process
inherits.

### Secure-execution mode

When a program runs with more privilege than the user who started it
(setuid, setgid, or file capabilities), the kernel tells the linker through
`AT_SECURE`, and the linker switches to secure-execution mode. In that mode
it ignores `LD_LIBRARY_PATH`, ignores `LD_PRELOAD` entries that contain a
slash, and preloads other entries only from the standard directories and
only if the library itself is setuid. Simply setting `LD_PRELOAD` before
running a setuid program therefore does nothing.

It does work in two situations the notes cover:

- **sudo with `env_keep`.** sudo removes `LD_PRELOAD` and `LD_LIBRARY_PATH`
  unless sudoers keeps them. The command sudo starts runs with real and
  effective user ID root, so it is not in secure-execution mode and honours
  the kept variable. See [sudo](sudo.md#environment-variables-env_reset-and-env_keep).
- **Missing or relocatable libraries.** If a setuid program or a root service
  has an `RPATH` or `RUNPATH` pointing to a writable directory, or looks for
  a library that does not exist in a directory you can write to, the
  secure-mode rules do not apply, because the path comes from the program,
  not the environment. The earlier repository page finds such lookups with
  `strace`, filtering for `ENOENT`.

### What the OSEP code does

Both OSEP examples build a shared object whose code runs when it is loaded:

- **10.1.10 (`LD_PRELOAD`).** The library defines its own `geteuid()`, finds
  the real one with `dlsym(RTLD_NEXT, ...)`, forks, and in the child makes a
  buffer executable with `mprotect` and jumps to it; the parent calls the
  real function so the program carries on normally. The buffer is
  `msfvenom` reverse-shell shellcode. Defining a function that a program
  imports is called function interposition; the same mechanism is used
  legitimately by memory debuggers and profilers.
- **10.1.11 (`LD_LIBRARY_PATH`).** The library runs code from a
  `__attribute__((constructor))` function, which executes as soon as the
  library is loaded. To be accepted in place of the real library it must
  also export the symbols the program expects, which the notes copy from
  `readelf` output of the original; otherwise the program fails with
  "symbol lookup error".

The shellcode and loader code are not reproduced (see the
[content policy](../content-policy.md#sensitive)). Two errors in the notes'
code: 10.1.11 says its payload is ROT13-encoded but decodes it with XOR
against a variable `key` that is never declared, so it does not compile as
written; and both compile with `-z execstack`, which makes the stack
executable and is not needed for the `mprotect` approach they use.

### /etc/ld.so.preload

The global preload file applies to every dynamically linked program on the
system, including setuid ones. On most systems it does not exist. Its
presence is a strong sign of a user-mode rootkit or an EDR or monitoring
agent; write access to it is root.

## Relevant tools

| Tool | Use here |
|---|---|
| [readelf](tool:readelf) | Shows `NEEDED`, `RPATH` and `RUNPATH` without running the program |
| [strace](tool:strace) | Shows every path the linker tries, including failed lookups |
| [linPEAS](tool:linpeas) | Checks `ld.so.conf` directories, `ld.so.preload` and sudo `env_keep` |
| [Linux Audit (auditd)](tool:linux-audit-auditd) | Watches `/etc/ld.so.preload` and linker configuration |

## Safe technical references

Libraries a program needs and the paths recorded in it, without executing
it (`ldd` can execute the program it inspects; do not use it on untrusted
binaries):

```bash class=assessment
readelf -d <binary> | grep -E 'NEEDED|RPATH|RUNPATH'
```

Every library lookup a program makes, and those that fail:

```bash class=assessment
strace -f -e trace=%file <program> 2>&1 | grep -E 'ENOENT|\.so'
```

The linker cache and its configuration:

```bash class=administration
ldconfig -p | head
```

```bash class=assessment
cat /etc/ld.so.conf /etc/ld.so.conf.d/*.conf
```

Directories named in the linker configuration that the current user can
write to:

```bash class=assessment
grep -hv '^#' /etc/ld.so.conf.d/*.conf 2>/dev/null | grep '^/' | xargs -r -I{} find {} -maxdepth 0 -writable 2>/dev/null
```

Whether a global preload file exists and who owns it:

```bash class=assessment
ls -l /etc/ld.so.preload 2>/dev/null; cat /etc/ld.so.preload 2>/dev/null
```

sudo settings that keep linker variables:

```bash class=assessment
sudo -l | grep -iE 'env_keep|LD_PRELOAD|LD_LIBRARY_PATH'
```

Running processes that have `LD_PRELOAD` in their environment (root):

```bash class=defensive
sudo grep -alsz LD_PRELOAD= /proc/[0-9]*/environ
```

## Important parameters

| Name | Kind | Meaning |
|---|---|---|
| `LD_PRELOAD` | Environment variable | Libraries loaded before all others |
| `LD_LIBRARY_PATH` | Environment variable | Directories searched before `RUNPATH`, the cache and the defaults |
| `DT_RPATH`, `DT_RUNPATH` | ELF dynamic section | Search paths stored in the program; `$ORIGIN` means the program's own directory |
| `/etc/ld.so.preload` | File | System-wide preload list |
| `/etc/ld.so.conf.d/` | Directory | Extra library directories for the cache |
| `AT_SECURE` | Auxiliary vector | Set by the kernel for setuid, setgid and capability programs; enables secure-execution mode |
| `-d` | `readelf` | Print the dynamic section |
| `-e trace=%file` | `strace` | Trace system calls that take a file name |
| `env_keep` | sudoers | Variables sudo keeps despite `env_reset` |

## Common mistakes

- Setting `LD_PRELOAD` and running a setuid binary, expecting it to load the
  library: secure-execution mode ignores it.
- Running `ldd` on an untrusted binary; some versions run the program to
  resolve its libraries.
- Treating every failed library lookup in `strace` output as a
  vulnerability: the linker tries several directories by design, and only a
  writable one in the search path matters.
- Forgetting that `$ORIGIN` in `RPATH` or `RUNPATH` makes the program's own
  directory part of the search path, so a writable program directory is
  enough.
- Leaving a test library or a modified `ld.so.preload` in place; a broken
  preload file can stop every program on the system from starting.

## Detection opportunities

- Any change to `/etc/ld.so.preload`, `/etc/ld.so.conf` or
  `/etc/ld.so.conf.d/` (auditd `-w ... -p wa`, file integrity monitoring).
- Processes, especially root or setuid ones, with `LD_PRELOAD` or
  `LD_LIBRARY_PATH` in their environment.
- Root processes mapping shared objects from `/tmp`, `/dev/shm`, `/var/tmp`
  or home directories (`/proc/<pid>/maps`, EDR module-load telemetry).
- New `.so` files compiled or written in world-writable directories.

## Mitigation

- Keep sudo's `env_reset` and never add linker variables to `env_keep`.
- Do not ship programs with `RPATH` or `RUNPATH` pointing outside root-owned
  directories; rebuild or patch them (`patchelf`) if they do.
- Keep library directories, the linker configuration and the preload file
  owned by root and not writable by others.
- Restrict `ptrace` with Yama (`kernel.yama.ptrace_scope` of 1 or higher),
  which limits run-time injection into other processes.
