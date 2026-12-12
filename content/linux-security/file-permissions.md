---
title: File permissions and privileged groups
description: World-writable files and directories and how to search for them correctly, groups that are equivalent to root (disk, shadow, adm, docker, lxd), raw disk access with debugfs, NFS exports with no_root_squash, and the find syntax errors in the source notes.
class: sensitive
status: unverified
origin: privilege-escalation/linux-privesc.md §7, §9
related:
  - linux-security/index
  - linux-security/scheduled-tasks-and-scripts
  - linux-security/users-and-passwords
  - linux-security/containers
  - linux-security/suid-and-capabilities
  - information-gathering/other-services
references:
  - man-find
  - man-chmod
  - man-debugfs
  - man-exports
  - man-showmount
  - man-mount
  - attack-t1222-002
  - cwe-732
  - cwe-276
  - cis-benchmarks
---

## Overview

Unix permissions decide who can read, write and execute each file. Many
privilege-escalation paths come down to one wrong permission: a script root
runs that others can write, a configuration directory that is
world-writable, or membership of a group whose members can read raw disks.
The notes cover world-writable files (OSCP 8.14), the `disk` group (OSCP 8.9)
and unmounted file systems (OSCP 8.15); the earlier repository page adds
writable account and sudoers files and NFS exports.

## Purpose

- Search for writable files and directories correctly, and know what each
  search actually finds.
- Recognise groups that are equivalent to root.
- Assess NFS exports for root-squash settings.

## Technical explanation

### Searching for writable locations

`find` has two different ways to ask about write access, and the notes mix
them:

- `-writable` asks the kernel whether **the current user** can write the
  file, taking ownership, groups and ACLs into account. This is usually the
  question you want answered during an assessment.
- `-perm` tests the **mode bits**. `-perm -0002` (or `-perm -o+w`) means "the
  write bit for others is set", that is, world-writable. `-perm -222` means
  write bits for owner, group **and** others are all set, which is a much
  narrower search than the notes' comment "world-writable" suggests.

Corrections to OSCP 8.14:

- `find / -perm -o w -type d` is invalid: `find` stops with
  `invalid mode '-o'`. The intended form is `-perm -o+w` (or `-perm -0002`).
  The same applies to `-perm -o x` and the combined expression that follows
  it.
- A list of world-**executable** directories is not useful; almost every
  directory is.
- World-writable directories with the sticky bit (`/tmp`, `/var/tmp`) are
  normal: the sticky bit stops users from deleting or renaming each other's
  files. World-writable directories **without** the sticky bit are the
  finding.

What makes a writable file dangerous is who reads or runs it: scripts that
root runs ([Scheduled tasks](scheduled-tasks-and-scripts.md)), files that
services load, `/etc/passwd`, `/etc/group` or `/etc/shadow`
([Users and passwords](users-and-passwords.md)), and anything under
`/etc/sudoers.d/` ([sudo](sudo.md)). A file under `/etc/sudoers.d/` must be
owned by root and not writable by others, or sudo ignores it and logs a
warning; write access to the directory is what matters.

### Groups that are equivalent to root

| Group | Why |
|---|---|
| `root`, `wheel`, `sudo`, `admin` | Usually granted full sudo in sudoers |
| `disk` | Read and write access to block devices such as `/dev/sda`: every file on the disk can be read, and with write access changed, regardless of file permissions |
| `shadow` | Read `/etc/shadow` on Debian-based systems: offline cracking of every password |
| `docker` | Controls the Docker daemon, which runs as root; see [Containers](containers.md) |
| `lxd` | Controls LXD; see [Containers](containers.md) |
| `adm` | Reads most of `/var/log`, which can contain credentials typed in the wrong field, tokens in URLs and sudo command lines |
| `video` | Reads the frame buffer: screenshots of the console |

### The disk group and debugfs

OSCP 8.9 abuses `disk` membership with `debugfs`, the ext2/3/4 file-system
debugger. `debugfs` opens the block device directly and walks the file
system's own structures, so the kernel's permission checks on files never
happen: with read access to the device, `debugfs` can list `/root` and print
`/etc/shadow` or root's SSH private key. It opens the device read-only by
default; `-w` opens it read-write. The notes list reading files, getting a
shell, changing permissions and adding a root account as goals; the steps
are not reproduced. Writing to a mounted file system with `debugfs -w` can
corrupt it.

### NFS exports with no_root_squash

An NFS server normally maps requests from a client's root user to the
anonymous user (`root_squash`). With `no_root_squash` in `/etc/exports`, the
client's root is root on the export too. Anyone who is root on any machine
that can mount the export can then create a root-owned setuid program on the
share and run it on the server as an ordinary user, if the server mounts that
path without `nosuid`. The earlier repository page shows the client-side
commands; they are not reproduced. `showmount -e` lists exports and the hosts
allowed to mount them; the squash options are visible only in
`/etc/exports` on the server.

## Relevant tools

| Tool | Use here |
|---|---|
| [debugfs](tool:debugfs) | Reads an ext2/3/4 file system directly from its block device |
| [showmount](tool:showmount) | Lists NFS exports and allowed clients |
| [linPEAS](tool:linpeas) | Highlights writable files in sensitive locations and privileged groups |

## Safe technical references

Your groups, and the members of the root-equivalent groups:

```bash class=assessment
id
```

```bash class=assessment
getent group sudo wheel admin disk shadow adm docker lxd video
```

Directories and files the current user can write to, outside `/proc` and
`/sys`:

```bash class=assessment
find / -xdev -writable -type d 2>/dev/null
```

```bash class=assessment
find / -xdev -writable -type f ! -path '/proc/*' ! -path '/sys/*' 2>/dev/null
```

World-writable directories without the sticky bit:

```bash class=assessment
find / -xdev -type d -perm -0002 ! -perm -1000 2>/dev/null
```

World-writable files owned by root:

```bash class=assessment
find / -xdev -type f -user root -perm -0002 2>/dev/null
```

Files with no owner or group (often left behind by deleted accounts or copied
archives):

```bash class=assessment
find / -xdev \( -nouser -o -nogroup \) 2>/dev/null
```

Who can read the disk devices:

```bash class=assessment
ls -l /dev/sd* /dev/nvme* /dev/vd* 2>/dev/null
```

NFS exports offered by a server, and its own export options (on the server):

```bash class=assessment
showmount -e <target>
```

```bash class=assessment
cat /etc/exports
```

## Important parameters

| Option | Command | Meaning |
|---|---|---|
| `-writable` | `find` | Writable by the current user |
| `-perm -0002`, `-perm -o+w` | `find` | Write bit for others set |
| `-perm -1000` | `find` | Sticky bit set |
| `-nouser`, `-nogroup` | `find` | Owner or group ID with no matching account |
| `-xdev` | `find` | Do not descend into other file systems |
| `-w` | `debugfs` | Open the file system read-write (default is read-only) |
| `root_squash`, `no_root_squash`, `all_squash` | `/etc/exports` | Map client root to the anonymous user; do not; map every user |
| `nosuid`, `nodev` | mount options | Ignore setuid bits; ignore device files |

## Common mistakes

- Using `-perm -222` or `-perm -o w` and reporting the result as "all
  world-writable directories".
- Reporting `/tmp` and `/var/tmp` as findings.
- Forgetting ACLs: `ls -l` shows a `+` after the mode when an ACL grants
  extra access; `getfacl` shows it, and `find -writable` accounts for it.
- Writing to a mounted file system with `debugfs -w`.
- Assuming NFS is safe because the export list is restricted by host name or
  address: anyone who controls an allowed client, or its address, is trusted.

## Detection opportunities

- Changes to permissions on sensitive files (`chmod`, `chown`, `setfacl`) in
  auditd, and file integrity monitoring of `/etc`.
- Processes other than backup and storage tools opening block devices
  (`/dev/sd*`, `/dev/nvme*`) for reading; `debugfs` execution on servers.
- Changes to group membership: writes to `/etc/group` and `/etc/gshadow`,
  `usermod` and `gpasswd` in the authentication log.
- NFS mounts from unexpected clients in the server's logs, and setuid files
  appearing on exported file systems.

## Mitigation

- Keep `/etc` and system directories at distribution permissions; fix
  world-writable files and directories without the sticky bit.
- Keep the `disk`, `shadow`, `docker` and `lxd` groups empty, or limited to
  administrators who already have root.
- Export NFS shares with `root_squash` (the default), restrict clients, mount
  them with `nosuid,nodev` on servers and clients, and use NFSv4 with
  Kerberos (`sec=krb5p`) where possible.
- Set a restrictive default `umask` (`027` or `077`) for service accounts.
