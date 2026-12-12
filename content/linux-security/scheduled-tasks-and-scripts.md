---
title: Scheduled tasks and scripts
description: Where cron, anacron, at and systemd timers keep jobs, how a job that runs as root trusts the scripts, directories, PATH and wildcards around it, why the source notes' tar example is not injectable while a relative wildcard is, and how to audit and harden scheduled jobs.
class: sensitive
status: unverified
origin: privilege-escalation/linux-privesc.md §6, §14
related:
  - linux-security/index
  - linux-security/file-permissions
  - linux-security/suid-and-capabilities
  - linux-security/assessment-tools
  - post-exploitation/persistence
references:
  - man-crontab
  - systemd-timer
  - systemd-service
  - systemd-exec
  - gnu-tar-checkpoints
  - defensecode-wildcards
  - attack-t1053-003
  - attack-t1053-006
  - attack-t1574-007
  - cwe-732
  - cwe-426
  - cwe-88
---

## Overview

Jobs that run on a schedule as root are a common escalation path because they
execute files and read directories that may be writable by others, and they
often call programs by name or pass wildcards to commands. Whoever can change
what the job runs, or the arguments it receives, gets the job's privileges.
The notes cover cron jobs (OSCP 8.3, OSEP 10.2.11), wildcard exploitation
(OSCP 8.8) and world-writable scripts invoked as root (OSCP 8.14); the
earlier repository page adds systemd services and timers and `PATH`
hijacking.

## Purpose

- Find every scheduled job on a host and what it runs, as which user.
- Decide whether an unprivileged user can influence a privileged job.
- Understand argument injection through wildcards, and write scripts that
  are not exposed to it.

## Technical explanation

### Where jobs live

| Location | Runs as | Notes |
|---|---|---|
| `/etc/crontab` | User named in each line | Has its own `SHELL` and `PATH` lines |
| `/etc/cron.d/*` | User named in each line | Packages drop jobs here |
| `/etc/cron.hourly`, `.daily`, `.weekly`, `.monthly` | root | Run by `run-parts` or anacron |
| `/var/spool/cron/crontabs/<user>` (Debian) or `/var/spool/cron/<user>` (RHEL) | That user | Edited with `crontab -e`; not readable by other users |
| `/etc/anacrontab` | root | Jobs for hosts that are not always on |
| `/var/spool/at`, `/var/spool/cron/atjobs` | Submitting user | One-off `at` jobs; `/etc/at.allow` and `/etc/at.deny` control who may submit |
| `/etc/cron.allow`, `/etc/cron.deny` | | Who may use `crontab` |
| systemd `*.timer` units | `User=` of the matching service, root by default | Listed with `systemctl list-timers` |

Cron logs where it ran a job, not the job's output. On Debian and Ubuntu,
rsyslog writes cron messages to `/var/log/syslog` (the notes' `grep CRON`);
`/var/log/cron.log` exists only if that rsyslog rule is enabled. RHEL and
Fedora use `/var/log/cron`. On hosts that log only to the journal, use
`journalctl -u cron` or `-u crond`. Jobs that other users run are often not
visible in any file you can read; pspy watches process creation and shows
them as they start.

### What makes a privileged job exploitable

- **A writable script.** If the file a root job executes is writable by you
  (OSCP 8.3, 8.14), anything appended to it runs as root at the next run. The
  notes append a reverse shell, or a command that adds a root account; those
  payloads are not reproduced. Check the script, every directory above it
  (a writable directory lets you replace the file even if the file itself is
  protected), and every file the script sources or executes.
- **A program called by name.** If a job runs `tar` rather than `/bin/tar`,
  the first match in the job's `PATH` runs. Cron jobs get `PATH` from
  `/etc/crontab` or the crontab's own `PATH=` line, not from your shell, so
  this matters only when a directory in that `PATH` is writable by you. The
  earlier repository page exports a `PATH` in the user's own shell and
  expects a root process to inherit it; that works only for programs you
  start yourself, such as a setuid binary (see
  [SUID and capabilities](suid-and-capabilities.md)).
- **A writable unit file or the program it starts.** A systemd service runs
  its `ExecStart=` command as root unless `User=` says otherwise. Write access
  to the unit file, a drop-in directory, or the program it names gives root
  at the next start or timer run.
- **A wildcard expanded in a directory you can write to.** See below.

### Wildcards and argument injection

The shell expands `*`, `?` and `[...]` into matching file names before the
command runs (OSCP 8.8.1). The command cannot tell a file name from an option
it was given on purpose. If a root job runs a command with a bare `*` in a
directory where you can create files, a file named like an option becomes an
option. The DefenseCode advisory "Back To The Future: Unix Wildcards Gone
Wild" (2014) documents the technique for `tar`, `chown`, `chmod` and
`rsync`. With GNU `tar`, the `--checkpoint` and `--checkpoint-action=exec=`
options run a command during archiving, so a root backup job of the form
`cd <dir> && tar czf <archive> *` in a user-writable directory runs a command
of that user's choosing. The earlier repository page shows the file names
that do this; they are not reproduced.

The notes' examples need correcting:

- `tar -cvf archive.tar.gz /var/log/*` (OSCP 8.8.3) is not injectable that
  way. The pattern expands to names that start with `/var/log/`, never with
  `-`, so no file name can be parsed as an option. Injection needs a
  **relative** wildcard such as `*` or `*.txt` in the current directory. This
  was confirmed with GNU tar: a relative `*` picked up a file named like an
  option, an absolute `/dir/*` did not.
- `ls /var/log/*`, `touch /tmp/file_*` and `cp /etc/* /tmp/backup/`
  (OSCP 8.8.3 and 8.8.4) show expansion, not a vulnerability. `touch` with a
  pattern that matches nothing creates a file with a literal `*` in its name.
  The real risks in file operations by root in shared directories are
  symbolic links and races (a name replaced between check and use), which
  `/tmp` mitigates with the sticky bit and the kernel's `protected_symlinks`
  setting.
- The notes link two external guides ("Tar Wildcard Injection", "Wildcards
  with tar") without addresses in the text; the DefenseCode advisory is the
  original source.

The fix is to end option parsing before the file names: `tar czf <archive>
-- *` or `./*` (names then start with `./`), or to use absolute paths.

## Relevant tools

| Tool | Use here |
|---|---|
| [pspy](tool:pspy) | Shows other users' cron and timer jobs as they start, without root |
| [linPEAS](tool:linpeas) | Lists cron files, timers and writable scripts and paths they use |
| [Linux Audit (auditd)](tool:linux-audit-auditd) | Watches job definitions and scripts for changes |

## Safe technical references

System cron files and your own crontab:

```bash class=assessment
ls -la /etc/crontab /etc/cron.d /etc/cron.hourly /etc/cron.daily /etc/cron.weekly /etc/cron.monthly /etc/anacrontab
```

```bash class=assessment
cat /etc/crontab /etc/cron.d/* 2>/dev/null
```

```bash class=assessment
crontab -l
```

Access-control files and spool directories (many will be unreadable as an
ordinary user, which is expected):

```bash class=assessment
ls -la /etc/cron.allow /etc/cron.deny /etc/at.allow /etc/at.deny /var/spool/cron 2>/dev/null
```

Cron activity in the logs:

```bash class=assessment
grep CRON /var/log/syslog
```

```bash class=assessment
journalctl -u cron --since today
```

Timers, when they last ran and when they run next:

```bash class=administration
systemctl list-timers --all
```

The full definition of a unit, including drop-ins, and the user it runs as:

```bash class=administration
systemctl cat <unit>
```

Unit files and drop-ins that the current user can write:

```bash class=assessment
find /etc/systemd /lib/systemd /usr/lib/systemd /run/systemd -writable 2>/dev/null
```

Permissions of a script a job runs and of every directory above it:

```bash class=assessment
namei -l <script-path>
```

Watch process creation for a few minutes to see jobs as they run:

```bash class=assessment
./pspy64
```

Audit rules that record changes to job definitions (root; add them to a file
under `/etc/audit/rules.d/` to make them persistent):

```bash class=defensive
sudo auditctl -w /etc/crontab -p wa -k cron
```

```bash class=defensive
sudo auditctl -w /etc/cron.d/ -p wa -k cron
```

```bash class=defensive
sudo auditctl -w /etc/systemd/system/ -p wa -k systemd-units
```

## Important parameters

| Option or field | Where | Meaning |
|---|---|---|
| `-l` | `crontab` | List the current user's crontab |
| `PATH=`, `SHELL=` | crontab files | Environment for the jobs in that file |
| `--all` | `systemctl list-timers` | Include inactive timers |
| `User=`, `ExecStart=` | systemd service | Account the service runs as; the command it runs |
| `-l` | `namei` | Show owner and permissions for each path component |
| `-w <path> -p wa -k <key>` | `auditctl` | Watch writes and attribute changes; tag events with a key |
| `--` | most commands | End of options: later arguments are names even if they start with `-` |
| `--checkpoint`, `--checkpoint-action` | GNU `tar` | Progress hooks; `exec=` runs a command (the injection target) |

## Common mistakes

- Checking the script but not the directories above it, or the files it
  sources.
- Expecting your shell's `PATH` to affect a root cron job.
- Calling every wildcard dangerous; only expansions that can produce names
  starting with `-`, passed to a command that has dangerous options, are.
- Looking for `/var/log/cron.log` on a system that logs cron to syslog or the
  journal, and concluding there are no jobs.
- Leaving a modified script in place after a test: restore the original and
  record the change.

## Detection opportunities

- Writes to cron files, cron directories, systemd unit directories and the
  scripts that jobs run (auditd watches, file integrity monitoring).
- Process lineage: `cron` or `systemd` starting a shell that starts `nc`,
  `bash -i`, `python` or `curl`, or a job that suddenly runs a different
  command line.
- File names in backup or working directories that start with `-` or `--`.
- New timers or services that appear outside change management
  (`systemctl list-timers` and `list-unit-files` compared with a baseline).

## Mitigation

- Keep job scripts and every parent directory owned by root and not writable
  by group or others; jobs should not run scripts from user-writable
  locations.
- Run jobs as a dedicated unprivileged user where root is not needed
  (`User=` in systemd, or the user field in `/etc/cron.d`).
- Use absolute paths for programs and files in scripts, set `PATH` explicitly
  at the top, and use `--` or `./*` before wildcards.
- Restrict `crontab` and `at` with `cron.allow` and `at.allow`.
- Use systemd sandboxing options for scheduled services
  (`ProtectSystem=`, `ReadWritePaths=`, `NoNewPrivileges=`).
