---
title: Linux assessment tools
description: What linPEAS, LinEnum, unix-privesc-check, linux-smart-enumeration, pspy, checksec and exploit suggesters each check, how to run them and keep their output, the source notes' wrong file names and options corrected, and how defenders can spot them running.
class: assessment
status: unverified
origin: privilege-escalation/linux-privesc.md §1
related:
  - linux-security/index
  - linux-security/enumeration
  - linux-security/kernel-vulnerabilities
  - post-exploitation/file-transfer
  - windows-security/assessment-tools
references:
  - peass-ng
  - gtfobins
  - attack-t1082
  - attack-t1083
  - cis-benchmarks
---

## Overview

Enumeration scripts run hundreds of the checks described in this section in
a few minutes and highlight the results that usually matter. They do not
exploit anything, but they are noisy, they miss things, and their
highlighting is a guess. The OSCP notes (8.17) list six tools; the earlier
repository page adds linux-smart-enumeration and pspy.

## Purpose

- Choose the right script for the situation, and run it so that the output
  is kept for analysis and reporting.
- Know each tool's blind spots, so a clean result is not mistaken for a
  clean host.
- Give defenders the indicators these tools leave.

## Technical explanation

### What each tool does

| Tool | What it checks | Notes |
|---|---|---|
| linPEAS | System, users, sudo, setuid, capabilities, cron and timers, writable paths, credentials in files, containers, cloud metadata, software versions | Colour-codes findings; the red/yellow highlight marks "almost certainly an escalation path" |
| LinEnum | Similar areas in a smaller shell script; `-k <keyword>` searches configuration files, `-t` runs thorough tests | No longer actively developed |
| unix-privesc-check | File permissions of programs and configuration that root uses | Needs a mode argument: `standard` or `detailed` |
| linux-smart-enumeration (lse) | Same areas as linPEAS, at verbosity levels `-l0` to `-l2` | Level 0 shows only findings most likely to matter |
| pspy | Watches process creation and file-system events without root | Shows cron jobs and scripts other users run |
| checksec | Binary hardening (RELRO, stack canary, NX, PIE, Fortify) and kernel hardening | |
| Linux Exploit Suggester | Matches the kernel version and packages against a list of CVEs | Version matching only; see [Kernel and package vulnerabilities](kernel-vulnerabilities.md) |

### Corrections to the notes

- **unix-privesc-check.** The notes run `./unix-privesc-check.sh`. The
  script from pentestmonkey is named `unix-privesc-check` (no extension), and
  version 1.x needs a mode: without `standard` or `detailed` it prints its
  usage and exits.
- **checksec.** The notes run `checksec --all`, which is not an option in
  either implementation. The shell version takes `--file=<binary>`,
  `--proc-all` and `--kernel`; the newer Go version uses subcommands such as
  `checksec file <binary>` and `checksec kernel`.
- **peepdf** is a PDF analysis tool for examining suspicious documents (it
  lists objects, streams and JavaScript in a PDF). It is not a privilege
  escalation tool and has nothing to do with the rest of OSCP 8.17; it
  belongs with malware triage of documents.
- **Exploit suggester.** The notes run `python3 exploit-suggester.py`
  without naming the project. The maintained Linux Exploit Suggester is a
  shell script (`linux-exploit-suggester.sh`); Linux Exploit Suggester 2 is a
  Perl script. Name the project and version in a report.
- **linPEAS report conversion.** The notes convert saved output with the
  PEASS-ng parsers: `peas2json.py <output.txt> <output.json>`, then
  `json2html.py` or `json2pdf.py`. These scripts live in the `parsers`
  directory of the PEASS-ng repository and run on your own machine, not the
  target.

### Running scripts safely

- Get the script from the project's release page and check its hash before
  copying it to a target; the earlier repository page pipes it from a web
  server straight into `sh`, which runs whatever is served without a copy to
  review or hash. File transfer methods are covered in
  [File transfer](../post-exploitation/file-transfer.md).
- Save the output with `tee` so it can be searched later and attached to the
  report; linPEAS output keeps its colour codes, which `less -R` displays.
- Run scripts from a directory you will clean up, and delete the script and
  output from the target when finished.
- Expect gaps: scripts do not know the business purpose of a cron job or a
  custom setuid binary. Follow up highlighted findings manually.

## Relevant tools

| Tool | Use here |
|---|---|
| [linPEAS](tool:linpeas) | Broadest automated check |
| [LinEnum](tool:linenum) | Shell enumeration with keyword search |
| [unix-privesc-check](tool:unix-privesc-check) | Permission-focused checks |
| [linux-smart-enumeration (lse)](tool:linux-smart-enumeration-lse) | Levelled output |
| [pspy](tool:pspy) | Process monitoring without root |
| [checksec](tool:checksec) | Binary and kernel hardening |
| [Linux Exploit Suggester](tool:linux-exploit-suggester) | CVE candidates by version |
| [peepdf](tool:peepdf) | PDF analysis (misplaced in the notes) |

## Safe technical references

linPEAS, keeping the output:

```bash class=assessment
./linpeas.sh | tee linpeas_output.txt
```

Convert saved linPEAS output to HTML on your own machine, from the PEASS-ng
`parsers` directory:

```bash class=administration
python3 peas2json.py linpeas_output.txt peass.json
```

```bash class=administration
python3 json2html.py peass.json peass.html
```

LinEnum, thorough mode with a keyword search, keeping the output:

```bash class=assessment
./LinEnum.sh -t -k password | tee linenum_output.txt
```

unix-privesc-check in standard mode:

```bash class=assessment
./unix-privesc-check standard | tee upc_output.txt
```

linux-smart-enumeration at level 1:

```bash class=assessment
./lse.sh -l1
```

Watch processes for a few minutes to catch scheduled jobs:

```bash class=assessment
./pspy64
```

Kernel hardening with Linux Exploit Suggester's checksec mode:

```bash class=assessment
./linux-exploit-suggester.sh --checksec
```

View coloured output later:

```bash class=administration
less -R linpeas_output.txt
```

## Important parameters

| Option | Tool | Meaning |
|---|---|---|
| `-a` | linPEAS | All checks, including slow ones |
| `-s` | linPEAS | Superfast mode: skip time-consuming checks |
| `-t`, `-k <keyword>` | LinEnum | Thorough tests; keyword to search for in files |
| `standard`, `detailed` | unix-privesc-check | Check depth (one is required) |
| `-l0`, `-l1`, `-l2` | lse | Verbosity level |
| `-f`, `-i <ms>` | pspy | Also print file-system events; scan interval |
| `--checksec`, `--uname <string>` | Linux Exploit Suggester | Kernel hardening report; analyse another kernel's version string |

## Common mistakes

- Reading only the highlighted lines and missing context-dependent findings.
- Reporting suggester output as confirmed vulnerabilities.
- Running scripts from `curl ... | sh` without keeping a copy or checking
  its hash.
- Leaving scripts and output (which can contain credentials found on the
  host) in `/tmp` on the target.
- Running `-a` (all checks) on a busy production server during working hours;
  it is slow and touches many files.

## Detection opportunities

- Shell scripts in `/tmp`, `/dev/shm` or `/var/tmp` that run hundreds of
  `find`, `grep`, `ls` and `cat` processes in quick succession, all with the
  same parent (process creation logging through auditd or EDR).
- File names and strings of the common tools (`linpeas`, `LinEnum`, `lse`,
  `pspy`) in file creation and process events; many EDR products detect them
  by signature.
- `pspy` uses inotify watches on many directories and reads `/proc`
  repeatedly, which is unusual for an interactive user.

## Mitigation

- The scripts find what is already wrong; fix the findings, and run the same
  scripts yourself as part of hardening and before audits.
- Restrict outbound connections from servers so tools are harder to
  download, and mount `/tmp`, `/var/tmp` and `/dev/shm` with `noexec` where
  software allows.
- Apply the CIS Benchmark for the distribution, which covers most of what
  these tools look for.
