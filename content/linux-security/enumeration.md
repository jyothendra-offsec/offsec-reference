---
title: Linux enumeration
description: Read-only commands that establish who you are on a Linux host, what it runs, what it listens on, what is installed and mounted, and which secrets are exposed in process lists — with the source notes' table corrected where commands were wrong or misdescribed.
class: assessment
status: unverified
origin: privilege-escalation/linux-privesc.md §2, §8
related:
  - linux-security/index
  - linux-security/assessment-tools
  - linux-security/file-permissions
  - linux-security/scheduled-tasks-and-scripts
  - credentials/credential-hunting
  - post-exploitation/situational-awareness
references:
  - attack-t1082
  - attack-t1057
  - attack-t1049
  - attack-t1016
  - attack-t1083
  - attack-t1040
  - man-proc
  - man-ss
  - man-ip
  - man-find
  - man-mount
  - man-tcpdump
  - cis-benchmarks
---

## Overview

Every Linux privilege-escalation path starts with the same questions: which
account and groups you have, which distribution and kernel the host runs,
what runs as root, which services listen only locally, what was installed by
hand, and what is mounted. The OSCP and OSEP notes share one enumeration table
for this; it is reproduced below with its errors fixed. Most of these commands
work as an unprivileged user and change nothing.

## Purpose

- Build a picture of the host before choosing a technique.
- Find services, software and mounts that are not visible from the network.
- Spot secrets that leak into process command lines or local traffic.
- Give administrators the same view, so they can see what an unprivileged
  account can learn about their systems.

## Technical explanation

### The enumeration table

The table from the notes (OSCP 8.1, repeated as OSEP 10.2.1), corrected:

| What | Command | What it shows |
|---|---|---|
| Current user | `id` | User and group IDs, including supplementary groups such as `sudo`, `adm`, `disk`, `docker` or `lxd` |
| Host name | `hostname` | The system's host name |
| Distribution, release, kernel | `cat /etc/os-release`, `cat /etc/issue`, `uname -a` | Distribution and version; kernel release and architecture. `/etc/issue` is the login banner and may have been edited |
| Processes | `ps aux` | Every process with its user and command line |
| Interfaces, routes, sockets | `ip a`, `ip route`, `ss -anp` | Addresses, routes, and all sockets; `-p` shows the owning process only for your own processes unless you are root |
| Firewall rules | `cat /etc/iptables/rules.v4` | The rules saved by `iptables-persistent`, not necessarily the live rule set (see below) |
| Scheduled jobs | `ls -lah /etc/cron*`, `crontab -l` | System cron directories and your own crontab; see [Scheduled tasks](scheduled-tasks-and-scripts.md) |
| Installed packages | `dpkg -l` (Debian, Ubuntu), `rpm -qa` (RHEL, Fedora, SUSE) | Package names and versions, to compare with advisories |
| Writable directories | `find / -writable -type d 2>/dev/null` | Directories **you** can write to (not "sensitive writable files"); see [File permissions](file-permissions.md) |
| Files by name | `locate password` | Paths from the `locate` database; it is rebuilt on a schedule by `updatedb`, so new files are missing |
| Mounts and disks | `cat /etc/fstab`, `mount`, `lsblk` | Configured and mounted file systems, and block devices |
| Kernel modules | `lsmod`, `/sbin/modinfo <module>` | Loaded modules and details of one module |
| setuid programs | `find / -perm -u=s -type f 2>/dev/null` | Files with the setuid bit; see [SUID and capabilities](suid-and-capabilities.md) |
| sudo rules | `sudo -l` | Commands you may run with sudo; see [sudo](sudo.md) |
| Automated checks | unix-privesc-check, linPEAS | See [Assessment tools](assessment-tools.md) |

Three rows of the original table were wrong:

- **"In-memory passwords: `strings /dev/mem -n10 | grep -i PASS`".** On
  current kernels `/dev/mem` is readable only by root, and kernels built with
  `CONFIG_STRICT_DEVMEM` (the default on major distributions) expose only
  device memory regions through it, not process memory. The command finds
  nothing useful as an ordinary user and is not a password check.
- **`sudo -i` listed under "SUID binaries".** `sudo -i` starts a root login
  shell if you are already allowed to; it is not an enumeration command.
  `sudo -l` is the check.
- **"Sensitive writable files (excluding /dev/null)".** The command lists
  directories writable by the current user, which is a different question
  from "sensitive" files.

The live firewall configuration needs root: `iptables -S` or
`nft list ruleset`. A saved rules file may be out of date or absent even when
rules are loaded.

### Internal services and listening addresses

Services that listen only on the loopback interface are invisible to a port
scan but reachable from a shell on the host. The notes list them with
`netstat -anlp` and `netstat -ano`. `netstat` comes from the deprecated
net-tools package and is often missing; `ss` replaces it. On Linux,
`netstat -o` shows TCP timers, not process IDs as it does on Windows, so
`netstat -ano` is a Windows habit that does not show owners here.

How to read the local address of a listening socket (OSCP 8.13.2, corrected):

| Local address | Meaning |
|---|---|
| `0.0.0.0` or `[::]` | Listening on every interface. Reachable from any network that can route to the host, unless a firewall blocks it |
| `127.0.0.1` or `[::1]` | Loopback only. Reachable only from the host itself, which makes it a target once you have a shell, and a candidate for [port forwarding](../tunneling-and-pivoting/index.md) |
| A specific address, for example `192.168.x.x` | Listening on that one interface. Anyone who can route to that address can connect; a private (RFC 1918) address is not a security boundary in itself, and the notes' "local network only" is an assumption to verify |

### Secrets in process lists and local traffic

The notes' "Inspecting service footprints" section (OSCP 8.2) looks for
credentials in two places:

- **Command lines.** Every user can read every process's command line
  through `/proc/<pid>/cmdline`, so a password passed as an argument (a
  database client, a backup script, `curl -u`) is visible while the process
  runs. The notes poll `ps` every second and filter for "pass"; pspy does the
  same more reliably and also catches short-lived processes. Mounting `/proc`
  with `hidepid=2` (or `hidepid=invisible` on recent kernels) hides other
  users' processes.
- **Loopback traffic.** Services that talk to each other in clear text over
  `lo` (HTTP basic authentication, FTP, database protocols without TLS) can be
  read by anyone who can capture packets, which needs root or the
  `CAP_NET_RAW` capability. The notes capture on `lo` and filter for "pass".
  Capturing other users' credentials is credential interception (ATT&CK
  T1040) and belongs only inside an agreed scope; the capture-to-file command
  below is the administrative form, useful for troubleshooting your own
  services.

### Software installed outside the package manager

Software unpacked or compiled by hand (OSCP 8.11) is not updated by the
package manager and often runs with weak permissions. Common places:
`/opt`, `/usr/local` (including `/usr/local/bin` and `/usr/local/src`),
`/usr/src`, `/var` (web roots and application data) and home directories.
Record the product and version, then look it up in vendor advisories.

The notes list `pkg_info` for "OpenBSD/FreeBSD". It is the OpenBSD and NetBSD
command; FreeBSD replaced it with `pkg info`.

### Unmounted file systems

A disk or partition that is present but not mounted (OSCP 8.15) may hold
backups, an old root file system or configuration. `mount -l` lists only what
is mounted; compare `lsblk -f` (every block device and its file system) with
`findmnt` (what is mounted where) and `/etc/fstab` (what should be). Mounting
a device needs root, or an `/etc/fstab` entry with the `user` or `users`
option.

## Relevant tools

| Tool | Use here |
|---|---|
| [linPEAS](tool:linpeas) | Runs the checks on this page and many more, with highlighted findings |
| [LinEnum](tool:linenum) | Shell enumeration script; `-t` for thorough tests |
| [linux-smart-enumeration (lse)](tool:linux-smart-enumeration-lse) | Enumeration at increasing verbosity levels |
| [pspy](tool:pspy) | Watches process creation without root, including other users' cron jobs |
| [tcpdump](tool:tcpdump) | Packet capture; needs root or `CAP_NET_RAW` |

## Safe technical references

Identity, host and kernel:

```bash class=assessment
id; hostname; uname -a; cat /etc/os-release
```

Accounts that have a login shell, and home directories you can list:

```bash class=assessment
grep -vE 'nologin|false$' /etc/passwd
```

```bash class=assessment
ls -la /home /root 2>/dev/null
```

Processes, with the user first so root-owned ones are easy to pick out:

```bash class=assessment
ps -eo user,pid,ppid,lstart,args --sort=user
```

Listening TCP and UDP sockets with their processes (process names appear
only for your own processes unless you run it as root):

```bash class=assessment
ss -tulpn
```

All sockets, including established connections:

```bash class=assessment
ss -anp
```

Routes and interfaces:

```bash class=administration
ip -brief address; ip route
```

The live firewall rules (root):

```bash class=administration
sudo nft list ruleset
```

```bash class=administration
sudo iptables -S
```

Installed packages:

```bash class=assessment
dpkg -l
```

```bash class=assessment
rpm -qa --last
```

Software outside the package manager's default paths:

```bash class=assessment
ls -la /opt /usr/local /usr/local/bin /usr/local/src /usr/src 2>/dev/null
```

Block devices, what is mounted, and what should be:

```bash class=assessment
lsblk -f; findmnt; cat /etc/fstab
```

Loaded kernel modules and the details of one:

```bash class=assessment
lsmod
```

```bash class=assessment
/sbin/modinfo <module>
```

Find whether `/proc` hides other users' processes (look for `hidepid` in
the options):

```bash class=assessment
findmnt -no OPTIONS /proc
```

Capture traffic on an interface to a file for later analysis in Wireshark
(root; exclude your own SSH session by address):

```bash class=administration
sudo tcpdump -i any -s 0 -w capture.pcap not host <your-ip>
```

## Important parameters

| Option | Command | Meaning |
|---|---|---|
| `-t`, `-u`, `-l`, `-p`, `-n` | `ss` | TCP, UDP, listening sockets only, show process, numeric addresses and ports |
| `-a` | `ss` | All sockets, listening and non-listening |
| `-eo <fields>`, `--sort=<field>` | `ps` | Choose output columns; sort by a column |
| `-writable` | `find` | Files the current user can write to (checks access, not mode bits) |
| `-perm -u=s` | `find` | setuid bit set (same as `-perm -4000`) |
| `-f` | `lsblk` | Show file system type, label and UUID |
| `-i <iface>`, `-s 0`, `-w <file>` | `tcpdump` | Interface (`any` for all), full packets, write to a pcap file |
| `-A` | `tcpdump` | Print packet payloads as ASCII (the notes' form) |
| `hidepid=` | `/proc` mount option | `0` everyone sees all processes; `1` other users' process directories are not readable; `2` or `invisible` they are hidden |

## Common mistakes

- Running `find /` or `locate` searches and trusting an empty result: errors
  are hidden with `2>/dev/null`, so directories you cannot read are skipped
  silently.
- Reading the saved iptables file as if it were the live firewall.
- Treating a service bound to a private address as unreachable.
- Running `ss -p` or `netstat -p` as an ordinary user and concluding that a
  listener has no owner: the process column is filled in only for your own
  processes.
- Using `netstat -ano` on Linux, expecting process IDs.
- Passing secrets on the command line in your own tooling during a test;
  they are visible to every user on the host.

## Detection opportunities

- Bursts of discovery commands (`id`, `uname -a`, `sudo -l`, `find / -perm`)
  from one interactive session or web-server process: process creation
  logging with auditd `execve` rules or an EDR agent.
- `sudo -l` produces an entry in the authentication log (`/var/log/auth.log`
  or `/var/log/secure`, or `journalctl _COMM=sudo`), including failed
  attempts.
- A packet capture started on a server, or a process opening a raw socket
  (`tcpdump`, `CAP_NET_RAW` use).
- Enumeration scripts written to `/tmp`, `/dev/shm` or `/var/tmp`.

## Mitigation

- Mount `/proc` with `hidepid=2` (or `invisible`) on multi-user and shared
  hosts, and keep secrets off command lines (use files with restrictive
  permissions, environment variables read by the service, or a secrets
  manager).
- Use TLS for local service-to-service traffic that carries credentials, even
  on loopback, where the hosts are shared.
- Bind services that are only used locally to `127.0.0.1` and firewall the
  rest; keep an inventory of listening ports.
- Track software installed outside the package manager and patch it.
- Apply the distribution's CIS Benchmark for permissions, mount options and
  logging.
