---
title: Linux security
description: How local privilege escalation and lateral movement work on Linux hosts, the order in which to check for them, and the pages that cover each area with read-only checks, detection and hardening.
class: sensitive
status: unverified
related:
  - privilege-escalation/index
  - credentials/credential-hunting
  - credentials/password-cracking
  - post-exploitation/index
  - tools/index
references:
  - attack-t1068
  - attack-t1548
  - cis-benchmarks
  - gtfobins
---

Local privilege escalation on Linux almost always comes from one of a few
places: something that runs as root and trusts a file, directory, program or
environment variable you control; a credential that is readable when it
should not be; group membership that is equivalent to root; or an unpatched
kernel or setuid program. Lateral movement from a Linux host usually reuses
what the host already holds: SSH keys and agents, Kerberos tickets and
keytabs, and the credentials of configuration-management and build systems.

This section is organised by mechanism. Each page explains how the mechanism
works, gives read-only commands that show whether a host is exposed, and
lists what defenders can observe and change. Abuse steps from the source
notes are described in prose; they are not reproduced as commands. See the
[content policy](../content-policy.md#sensitive).

## Suggested order of checks

1. **Context.** Who you are, which groups you are in, what the system is and
   what it runs: [Enumeration](enumeration.md).
2. **Quick wins that need no exploit.** Rules in sudoers
   ([sudo](sudo.md)), readable or writable account files
   ([Users and passwords](users-and-passwords.md)), and groups that grant
   root, such as `disk`, `docker` and `lxd`
   ([File permissions](file-permissions.md), [Containers](containers.md)).
3. **Things root runs on your behalf.** Setuid programs and file
   capabilities ([SUID and capabilities](suid-and-capabilities.md)), cron
   jobs, timers and scripts ([Scheduled tasks and scripts](scheduled-tasks-and-scripts.md)),
   and libraries that root processes load
   ([Shared libraries](shared-libraries.md)).
4. **Stored credentials.** Configuration files, histories and keys
   ([Credential hunting](../credentials/credential-hunting.md)), SSH keys and
   agents ([SSH security](ssh-security.md)), automation secrets
   ([DevOps tooling](devops-tooling.md)) and Kerberos material
   ([Kerberos on Linux](kerberos-on-linux.md)).
5. **Known vulnerabilities, last.** Kernel and setuid-package CVEs
   ([Kernel and package vulnerabilities](kernel-vulnerabilities.md)).
   Exploits for these can crash or corrupt a production host.

Automated scripts such as linPEAS cover most of these checks at once; see
[Assessment tools](assessment-tools.md) for what each one does and how to
read its output.

## Pages in this section

| Page | Covers |
|---|---|
| [Enumeration](enumeration.md) | System, user, process, network, package and mount information |
| [Users and passwords](users-and-passwords.md) | `/etc/passwd` and `/etc/shadow` formats, hash schemes, writable and readable account files |
| [sudo](sudo.md) | Reading sudoers rules, shell escapes, `env_keep`, sudo CVEs and cached credentials |
| [SUID and capabilities](suid-and-capabilities.md) | Setuid and setgid programs, custom binaries, file capabilities |
| [Scheduled tasks and scripts](scheduled-tasks-and-scripts.md) | Cron, systemd timers and services, writable scripts, wildcard argument injection, `PATH` |
| [File permissions](file-permissions.md) | World-writable files, privileged groups, the `disk` group, NFS `no_root_squash`, unmounted file systems |
| [Shared libraries](shared-libraries.md) | The dynamic linker search order, `LD_PRELOAD`, `LD_LIBRARY_PATH`, missing-library hijacking |
| [Kernel and package vulnerabilities](kernel-vulnerabilities.md) | The kernel CVE table from the notes, corrected, with PwnKit, Baron Samedit and later issues |
| [Containers](containers.md) | The `docker` and `lxd` groups, privileged containers, exposed sockets |
| [SSH security](ssh-security.md) | Private keys, `authorized_keys`, ControlMaster sockets, agent forwarding, tmux and screen sessions |
| [DevOps tooling](devops-tooling.md) | Ansible inventories, playbooks and vaults; Artifactory backups and database |
| [Kerberos on Linux](kerberos-on-linux.md) | Keytabs, credential caches, `KRB5CCNAME`, Impacket with Kerberos |
| [Assessment tools](assessment-tools.md) | linPEAS, LinEnum, unix-privesc-check, lse, pspy, checksec and exploit suggesters |

## Sources

This section migrates chapter 8 of the OSCP notes ("Linux Privilege
Escalation"), sections 10.1.10 to 10.3.12 of the OSEP notes ("Linux":
shared libraries, privilege escalation and lateral movement) and the
repository's earlier `privilege-escalation/linux-privesc.md`. The reverse
shell, payload and loader material in OSEP 10.1.1 to 10.1.9 is covered under
[Post-exploitation](../post-exploitation/index.md). Corrections to the notes
are stated on the page where the topic appears.
