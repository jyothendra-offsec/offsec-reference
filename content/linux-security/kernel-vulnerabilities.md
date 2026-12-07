---
title: Kernel and package vulnerabilities
description: The kernel and setuid-package CVE table from the source notes with each entry corrected against NVD and the original advisories, the later issues the earlier repository page added (Looney Tunables, GameOver(lay), nf_tables), why version matching misleads on distribution kernels, and read-only version checks.
class: research
status: unverified
origin: privilege-escalation/linux-privesc.md §10, §14
related:
  - linux-security/index
  - linux-security/sudo
  - linux-security/assessment-tools
  - information-gathering/vulnerability-scanning
references:
  - attack-t1068
  - nvd-cve-2010-3904
  - nvd-cve-2010-4258
  - nvd-cve-2012-0056
  - nvd-cve-2016-5195
  - nvd-cve-2016-5696
  - nvd-cve-2017-8890
  - nvd-cve-2018-8897
  - nvd-cve-2019-7304
  - nvd-cve-2020-14386
  - nvd-cve-2021-4034
  - qualys-pwnkit
  - nvd-cve-2021-3156
  - qualys-baron-samedit
  - nvd-cve-2021-33034
  - nvd-cve-2022-0847
  - nvd-cve-2021-3560
  - ghsl-polkit-cve-2021-3560
  - nvd-cve-2023-4911
  - qualys-looney-tunables
  - nvd-cve-2023-2640
  - nvd-cve-2023-32629
  - wiz-gameoverlay
  - nvd-cve-2024-1086
  - cisa-kev
---

## Overview

A kernel vulnerability, or one in a setuid-root program installed everywhere
such as `pkexec` or `sudo`, gives root regardless of how carefully the host
is configured. Exploits for them are the last resort in an assessment: they
depend on exact versions and configuration, and a failed kernel exploit can
panic or corrupt a production host. The OSCP notes (8.7) give a table of
thirteen CVEs with links to public exploits; the earlier repository page adds
later issues. This page keeps the table as a research reference, corrected,
and links the advisories instead of exploit code.

## Purpose

- Know what each commonly cited Linux local privilege-escalation CVE is,
  which versions it affects and what fixes it.
- Collect the version information needed to check a host against
  advisories, without running exploit code.
- Avoid the most common error: matching upstream version numbers against
  distribution kernels.

## Technical explanation

### Why version matching misleads

Distributions back-port security fixes into their own kernel and package
builds without changing the upstream version number. A RHEL 8 kernel reports
4.18 for its whole life while receiving fixes from much newer upstream
releases; an Ubuntu kernel such as `5.15.0-<n>-generic` is fixed or not
depending on `<n>`. Tools that compare `uname -r` with upstream ranges, such
as Linux Exploit Suggester, therefore report many false positives and some
false negatives. The reliable source is the distribution's own security
tracker or advisory for the package version installed.

### The notes' table, corrected

The notes' table (OSCP 8.7) lists a name and a target version range for each
CVE, and links to an exploit. Several descriptions and ranges were wrong; the
table below gives the corrected description and the affected range from NVD
or the original advisory.

| CVE | Name | What it is | Affected (per NVD or advisory) | Notes' error |
|---|---|---|---|---|
| CVE-2010-3904 | RDS | Missing user-pointer check in the RDS socket protocol (`rds_page_copy_user`) | Kernels before 2.6.36 | |
| CVE-2010-4258 | Full Nelson | The kernel did not reset the address limit when a thread exited after an oops, so a crash could write kernel memory. The public "Full Nelson" exploit chains it with two Econet bugs, CVE-2010-3849 and CVE-2010-3850 | Kernels before 2.6.36.2 | "2.6.37 (RedHat / Ubuntu 10.04)" is the title of the exploit, which was tested up to 2.6.37 release candidates |
| CVE-2012-0056 | Mempodipper | Insufficient permission check when writing to `/proc/<pid>/mem` | 2.6.39 to before 3.2.2 | |
| CVE-2016-5195 | Dirty COW | Race in the copy-on-write handling of private memory mappings lets a user write to read-only files | Kernels from 2.6.22 until the October 2016 fixes (4.8.3, 4.7.9, 4.4.26) | "<= 3.19.0-73.8" is an Ubuntu package version, not a kernel version |
| CVE-2016-5696 | TCP challenge ACK | Off-path attackers can infer TCP sequence numbers through the shared challenge-ACK counter and inject into or reset connections | 3.6 to before 4.7 | Listed as "TCP Remote Code Execution" and as a privilege-escalation exploit; it is neither |
| CVE-2017-8890 | | Double free in `inet_csk_clone_lock` in the IPv4 stack | Through 4.10.15 | Described as a "race condition"; it is a double free |
| CVE-2018-8897 | POP SS / MOV SS | Debug exceptions deferred by `MOV SS` or `POP SS` were mishandled by several operating systems | On Linux, a local denial of service (fixed by commit d8ba61ba58c8) | "Insecure use of a memory barrier"; and it is not a Linux privilege escalation |
| CVE-2019-7304 | dirty_sock | snapd's API socket trusted the UID parsed from a crafted socket address, so any local user could call privileged API functions | snapd 2.28 to before 2.37.1 | Described as "race condition in OverlayFS" affecting kernels 4.10 to 4.15; it is a snapd bug, not a kernel bug |
| CVE-2021-4034 | PwnKit | Out-of-bounds read and write in polkit's `pkexec` when started with an empty argument list | Every `pkexec` version since its first release in May 2009, until patched (Qualys) | Listed as a kernel bug affecting "4.4 to 5.8"; it is a polkit bug independent of the kernel |
| CVE-2020-14386 | AF_PACKET | Memory corruption in `tpacket_rcv` in packet sockets | Fixed in 5.9-rc4; needs `CAP_NET_RAW`, which unprivileged user namespaces can provide | Described as "OverlayFS" |
| CVE-2021-3156 | Baron Samedit | Heap overflow in sudo's argument unescaping | sudo 1.7.7 to 1.7.10p9, 1.8.2 to 1.8.31p2, 1.9.0 to 1.9.5p1; fixed in 1.9.5p2 | The notes give "< 1.9.5p2", which includes unaffected versions; see [sudo](sudo.md#sudo-vulnerabilities-to-check-by-version) |
| CVE-2021-33034 | | Use-after-free in the Bluetooth HCI layer when destroying an HCI channel | Before 5.12.4 | "5.4 to 5.10.4" is not the NVD range; exploitation needs Bluetooth support |
| CVE-2022-0847 | Dirty Pipe | Uninitialised pipe-buffer flags let a user overwrite data in read-only files through the page cache | 5.8 until 5.16.11, 5.15.25 and 5.10.102 | |

> [!WARNING]
> **Needs review:** the Dirty COW start version (2.6.22) and fix releases are
> from the kernel's stable changelogs as summarised in distribution
> advisories, not from the NVD entry, which lists fixed versions per
> distribution. Check the NVD record and your distribution's tracker.

### Later issues from the earlier repository page

| CVE | Name | What it is | Affected |
|---|---|---|---|
| CVE-2021-3560 | polkit D-Bus | polkit could be made to skip authentication when the requesting D-Bus connection closed at the right moment | polkit 0.113 onwards until patched (GitHub Security Lab); confirmed on RHEL 8, Fedora, Debian testing and Ubuntu 20.04 |
| CVE-2023-4911 | Looney Tunables | Buffer overflow in glibc's dynamic loader when parsing `GLIBC_TUNABLES`, reachable through any setuid program | glibc 2.34 and later until patched (introduced April 2021) |
| CVE-2023-2640, CVE-2023-32629 | GameOver(lay) | Ubuntu-specific OverlayFS changes let file capabilities be copied without checks | Ubuntu kernels only; fixed in Ubuntu updates of July 2023 |
| CVE-2024-1086 | nf_tables | Use-after-free in netfilter's `nf_tables` verdict handling | 3.15 up to the 6.8 fix and its stable back-ports; in the CISA Known Exploited Vulnerabilities catalogue |

> [!WARNING]
> **Needs review:** the polkit CVE-2021-3560 start version (0.113) comes from
> the GitHub Security Lab write-up and is not repeated in the NVD summary;
> confirm against the distribution advisory.

### How to use this table

Collect the kernel release, the distribution and its version, and the
versions of `sudo`, `polkit` and `glibc`, then look each CVE up in the
distribution's tracker (Ubuntu CVE tracker, Debian security tracker, Red Hat
CVE database). Searching a local copy of Exploit-DB with SearchSploit or
running Linux Exploit Suggester gives candidates, not answers. Public exploit
code must be read and understood before it is run in a lab, and kernel
exploits should not be run against production systems without the owner's
explicit agreement to the risk.

## Relevant tools

| Tool | Use here |
|---|---|
| [Linux Exploit Suggester](tool:linux-exploit-suggester) | Lists candidate CVEs from the kernel version and installed packages |
| [SearchSploit](tool:searchsploit) | Offline search of the Exploit-DB archive by product and version |
| [checksec](tool:checksec) | Shows which kernel hardening features are enabled |

## Safe technical references

Kernel release, build string and architecture:

```bash class=administration
uname -r; uname -v; uname -m
```

```bash class=administration
cat /proc/version
```

Distribution and version:

```bash class=administration
cat /etc/os-release
```

Versions of the setuid-root packages and glibc in the tables:

```bash class=administration
sudo -V | head -n 1
```

```bash class=administration
pkexec --version
```

```bash class=administration
ldd --version | head -n 1
```

The installed kernel and polkit package versions, for the distribution
tracker (Debian and Ubuntu; RHEL and Fedora):

```bash class=administration
dpkg -l 'linux-image-*' 'policykit-1' 'polkitd' 2>/dev/null | grep '^ii'
```

```bash class=administration
rpm -q kernel polkit glibc sudo
```

Whether `pkexec` still has its setuid bit. Removing it (`chmod 0755`) was the
temporary PwnKit mitigation in the Qualys advisory:

```bash class=assessment
ls -l /usr/bin/pkexec
```

Whether unprivileged user namespaces are allowed (several kernel exploits,
including CVE-2020-14386 and CVE-2024-1086, rely on them to gain
`CAP_NET_RAW` or `CAP_NET_ADMIN` inside a namespace):

```bash class=assessment
sysctl user.max_user_namespaces kernel.unprivileged_userns_clone 2>/dev/null
```

## Important parameters

| Item | Meaning |
|---|---|
| `uname -r` | Kernel release, including the distribution's build suffix |
| `uname -v` | Build number and date; on Ubuntu the build number identifies the package update |
| `user.max_user_namespaces` | `0` disables user namespaces for everyone |
| `kernel.unprivileged_userns_clone` | Debian and Ubuntu: `0` stops unprivileged users creating user namespaces |
| `kernel.apparmor_restrict_unprivileged_userns` | Ubuntu 23.10 and later: restricts unprivileged user namespaces through AppArmor |

## Common mistakes

- Comparing `uname -r` with upstream version ranges on a distribution kernel.
- Running a kernel exploit on a production host to "confirm" a finding.
- Treating PwnKit, Baron Samedit or Looney Tunables as kernel issues and
  checking the kernel version for them.
- Trusting an exploit's title for its affected versions.
- Missing that a container shares the host kernel: a kernel exploit from a
  container compromises the host.

## Detection opportunities

- Kernel oops, panic and "general protection fault" messages
  (`journalctl -k`, `dmesg`), which failed exploits often leave behind.
- `pkexec` started with an empty argument list or an unusual environment
  (`GCONV_PATH`, `CHARSET`), and setuid programs started with
  `GLIBC_TUNABLES` set.
- Compilation (`gcc`, `cc`) or new ELF files in `/tmp`, `/dev/shm` and home
  directories on servers that are not build hosts.
- Unprivileged processes creating user and network namespaces
  (`unshare`, `clone` with namespace flags) where that is not normal.

## Mitigation

- Patch kernels, `sudo`, `polkit` and `glibc` promptly, and reboot or use
  live patching so the fixed kernel actually runs.
- Track the CISA Known Exploited Vulnerabilities catalogue for prioritisation.
- Restrict unprivileged user namespaces where workloads do not need them, and
  restrict `ptrace` with Yama.
- Remove the setuid bit from programs that are not used (for example
  `pkexec` on servers without a desktop policy agent).
- Do not run untrusted containers on hosts that hold sensitive data: they
  share the kernel.
