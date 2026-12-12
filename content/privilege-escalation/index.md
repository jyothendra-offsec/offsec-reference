---
title: Privilege escalation
description: The ideas behind local privilege escalation on Linux and Windows — what "running as root or SYSTEM" requires, the four families of causes, and how to work through a host in order — with links to the checklists and to the Linux security, Windows security and Active Directory sections.
class: sensitive
status: unverified
related:
  - linux-security/index
  - windows-security/index
  - active-directory/index
  - credentials/index
  - methodology
references:
  - attack-t1068
  - attack-t1548
  - mitre-attack
  - gtfobins
  - lolbas
---

Privilege escalation is the step from the account you have to an account
with more rights: usually from a service or user account to root on Linux
or to an administrator or SYSTEM on Windows, and in a domain from a user to
a domain administrator. On a single host it almost always has one of four
causes:

1. **Something privileged trusts something you control.** A root cron job
   runs a script you can edit; a SYSTEM service starts a binary in a
   directory you can write; sudo lets you run a program that can start a
   shell; a setuid binary loads a library from a path you choose.
2. **Your account already holds the rights, indirectly.** Membership in
   `docker`, `lxd` or `disk` on Linux, or `SeImpersonatePrivilege`,
   `SeBackupPrivilege` or Backup Operators on Windows, is root or SYSTEM in
   all but name.
3. **A credential is readable.** A password in a configuration file,
   history, the registry, a backup or memory; a private key; a reused
   password.
4. **Software is vulnerable.** The kernel, a setuid package, a driver or a
   service has a known flaw and the fix is missing.

The first three are configuration problems and are usually safe to confirm
with read-only checks. The fourth needs an exploit, which can crash or
corrupt the host, so it comes last.

## How to work through a host

- **Enumerate before acting.** Identity, groups, privileges, the OS build,
  running processes and services, scheduled jobs, and what listens only on
  localhost. Most escalation paths are visible in that output.
- **Ask of every privileged thing: what does it read, write or execute,
  and can I change any of it?** That one question covers services, cron
  jobs, sudo rules, setuid programs, scheduled tasks, autoruns and DLL or
  shared-library loading.
- **Look for credentials everywhere you can read,** and try each one
  against every account and service in scope.
- **Run an automated tool, then confirm by hand.** linPEAS, winPEAS and
  PrivescCheck are broad but noisy; every finding needs a manual check.
- **Check missing patches last,** against the exact build, and prefer
  reporting a missing update to exploiting it outside a lab.
- **Record everything you change,** so it can be reversed and reported.
  See [Evidence and clean-up](../post-exploitation/evidence-and-cleanup.md).

## Pages

| Page | Use it for |
|---|---|
| [Linux checklist](linux-checklist.md) | A short ordered list of Linux checks, each linked to the page that explains it |
| [Windows checklist](windows-checklist.md) | The same for Windows hosts |
| [Linux security](../linux-security/index.md) | The full Linux pages: sudo, SUID and capabilities, cron and systemd, shared libraries, containers, kernel CVEs, assessment tools |
| [Windows security](../windows-security/index.md) | The full Windows pages: privileges and tokens, services, registry and scheduled tasks, UAC, missing updates, assessment tools |
| [Active Directory](../active-directory/index.md) | Escalation inside a domain: roasting, ACLs, delegation, AD CS, Group Policy |
| [Credentials](../credentials/index.md) | Credential hunting, password cracking and the Windows credential stores |

## Sources

This section replaces the repository's earlier `privilege-escalation/`
folder (`linux-privesc.md`, `windows-privesc.md` and
`active-directory-privesc.md`), whose content now lives in the Linux
security, Windows security, Credentials and Active Directory sections. The
checklists follow the order of the OSCP notes' methodology chapter
(19.3, "Privilege Escalation"), with its errors corrected on the linked
pages.
