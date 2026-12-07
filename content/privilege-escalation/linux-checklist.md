---
title: Linux privilege escalation checklist
description: An ordered checklist for finding local privilege escalation paths on a Linux host — context, sudo, groups, setuid and capabilities, scheduled jobs, writable files, credentials, internal services and kernel versions — each item linked to the page with the commands, corrections and defences.
type: overview
class: sensitive
status: unverified
origin: privilege-escalation/linux-privesc.md
related:
  - privilege-escalation/index
  - linux-security/index
  - linux-security/enumeration
  - linux-security/assessment-tools
  - credentials/credential-hunting
references:
  - gtfobins
  - attack-t1548-001
  - attack-t1548-003
  - attack-t1053
  - attack-t1068
  - peass-ng
---

## Overview

Work down the list; stop and dig deeper wherever an item turns something
up. Each item names the question to answer and the page that shows how.
The commands below are read-only. Everything that would change the host is
described on the linked pages, not here.

The OSCP notes' version of this list (19.3.1) opens with "principles to
becoming root": adding a user, granting it passwordless sudo, and copying
`/bin/bash` to a setuid file. Those are ways of *keeping* root once it has
been obtained, which is persistence; they are covered as concepts in
[Persistence](../post-exploitation/persistence.md). The list's other
errors (reading `/dev/mem` for passwords, which needs root and is blocked
by `STRICT_DEVMEM` on most kernels; the PwnKit "easy win", which is a
polkit bug rather than a kernel one) are corrected on the linked pages.

## Checklist

### 1. Context

- [ ] Who am I, which groups, which host and kernel?
      [Enumeration](../linux-security/enumeration.md)
- [ ] Am I in a container? [Containers](../linux-security/containers.md)
- [ ] Is the shell usable (TTY, job control)?
      [Shells](../post-exploitation/shells.md)

```bash class=assessment
id; hostname; uname -a; cat /etc/os-release
```

### 2. Rights the account already has

- [ ] What may I run with sudo, and does any of it allow a shell or file
      write? [sudo](../linux-security/sudo.md), [GTFOBins](https://gtfobins.github.io/)
- [ ] Am I in `docker`, `lxd`, `disk`, `adm`, `shadow` or another
      privileged group?
      [File permissions](../linux-security/file-permissions.md),
      [Containers](../linux-security/containers.md)

```bash class=assessment
sudo -l
id -Gn
```

### 3. Programs that run as root on my behalf

- [ ] Setuid and setgid programs, especially non-standard ones; file
      capabilities.
      [SUID and capabilities](../linux-security/suid-and-capabilities.md)
- [ ] Cron jobs, systemd timers and services: can I change what they run,
      or a file they read? Do they use wildcards or a relative `PATH`?
      [Scheduled tasks and scripts](../linux-security/scheduled-tasks-and-scripts.md)
- [ ] Processes started by root at intervals (watch with pspy).
      [Assessment tools](../linux-security/assessment-tools.md)
- [ ] Libraries loaded by root processes from writable paths.
      [Shared libraries](../linux-security/shared-libraries.md)

```bash class=assessment
find / -perm -4000 -type f 2>/dev/null
getcap -r / 2>/dev/null
ls -la /etc/cron* /var/spool/cron 2>/dev/null; systemctl list-timers --all
```

### 4. Files I should not be able to change or read

- [ ] Writable `/etc/passwd`, readable `/etc/shadow`, writable service
      files or scripts. [Users and passwords](../linux-security/users-and-passwords.md),
      [File permissions](../linux-security/file-permissions.md)
- [ ] Non-standard content in `/opt`, `/srv`, `/var/www`, home directories
      and mounted shares; NFS exports with `no_root_squash`.

```bash class=assessment
ls -l /etc/passwd /etc/shadow /etc/sudoers
find / -writable -type f -not -path '/proc/*' -not -path '/sys/*' 2>/dev/null | head -50
```

### 5. Credentials

- [ ] Passwords in configuration files, scripts, histories, databases and
      backups; reuse across accounts.
      [Credential hunting](../credentials/credential-hunting.md)
- [ ] SSH private keys, agent sockets, ControlMaster sockets.
      [SSH security](../linux-security/ssh-security.md)
- [ ] Automation secrets: Ansible, CI, Artifactory.
      [DevOps tooling](../linux-security/devops-tooling.md)
- [ ] Kerberos keytabs and ticket caches on domain-joined hosts.
      [Kerberos on Linux](../linux-security/kerberos-on-linux.md)

### 6. Services listening only locally

- [ ] Web applications, databases and admin interfaces bound to
      127.0.0.1; what account they run as.
      [Enumeration](../linux-security/enumeration.md),
      [Tunneling and pivoting](../tunneling-and-pivoting/index.md) for
      reaching them from your host.

```bash class=assessment
ss -tlnp
ps -eo user,pid,cmd --sort=user | grep -v '^\[' | head -60
```

### 7. Automated sweep

- [ ] Run linPEAS (or lse) and confirm each finding by hand.
      [Assessment tools](../linux-security/assessment-tools.md)

### 8. Known vulnerabilities, last

- [ ] Kernel version, sudo version, polkit and other setuid packages
      against known CVEs; test exploits only where the scope allows a crash.
      [Kernel and package vulnerabilities](../linux-security/kernel-vulnerabilities.md)

```bash class=assessment
uname -r; sudo --version | head -1; pkexec --version
```
