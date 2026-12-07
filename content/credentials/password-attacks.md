---
title: Online password attacks
description: How online password guessing and password spraying work against SSH, FTP, SMB, RDP, WinRM, databases and web logins — Hydra and NetExec options from the source notes, wordlists, the events each attempt leaves, and the lockout, MFA and exposure controls that stop them.
class: sensitive
status: unverified
related:
  - credentials/index
  - credentials/password-cracking
  - credentials/default-credentials
  - active-directory/netexec
  - information-gathering/remote-access-services
  - information-gathering/web-enumeration
references:
  - attack-t1110
  - attack-t1110-001
  - attack-t1110-003
  - ms-account-lockout-threshold
  - ms-get-addefaultdomainpasswordpolicy
  - ms-event-4625
  - ms-event-4771
  - ms-event-4776
  - nist-800-63b
  - owasp-cs-authn
  - owasp-cs-credential-stuffing
---

## Overview

An online password attack tries passwords against a live login service and
reads the service's answer. It differs from cracking, which tests guesses
against a captured hash offline (see [Password cracking](password-cracking.md)).
Because every attempt reaches the target, online attacks are slow, noisy and
limited by lockout policies. The source notes cover two shapes of attack:
brute force (many passwords for one account) and spraying (one or a few
passwords across many accounts), using Hydra and CrackMapExec/NetExec.

## Purpose

- Tell brute force, spraying and credential stuffing apart, and know which
  one a command actually performs.
- Understand the options of the tools in the source well enough to review a
  test plan or a log.
- Know the lockout and logging settings to read before any authorized test,
  and the events that reveal an attack in progress.

## Technical explanation

### Online brute force

Brute force fixes the account and varies the password. Hydra does this for
dozens of protocols; the source uses it against SSH, FTP, SMB, Telnet,
MySQL, PostgreSQL, SMTP and HTTP basic authentication (`http-get`) with one
user name (`-l`) and a password list (`-P`), and with a password list alone
against VNC, Redis and SNMP, which have no user names. Each guess is a
full login attempt, so the rate is limited by the service: SSH servers drop
parallel connections beyond their `MaxStartups` limit, and Hydra itself
suggests reducing the default 16 parallel tasks for SSH.

Against any account covered by a lockout policy, brute force locks the
account long before it succeeds. That makes it practical mainly against
services with no lockout (many FTP, database and appliance logins) and
against accounts excluded from lockout, which is itself a finding.

### Password spraying

Spraying fixes the password and varies the account: one likely password
(a season and year, the company name with a digit) is tried once against
every user, then the tester waits for the lockout observation window to pass
before the next password. Each account sees one failure per round, so a
lockout threshold of three or more is never reached.

The source's NetExec and CrackMapExec examples pass a user list and a
password list together with `--continue-on-success`. That tries **every**
password for **every** user: it is brute force across all accounts, not a
spray, and it locks accounts quickly. NetExec 1.5 adds safeguards for this:
`--no-bruteforce` pairs the two lists line by line instead of combining them,
and `--ufail-limit`, `--fail-limit` and `--gfail-limit` stop after a number of
failures per user, per host or overall.

The OSEP notes also spray NTLM hashes over WinRM (`-H` with a hash list). That
is pass-the-hash at scale rather than password guessing; it is covered on
[NTLM](ntlm.md#pass-the-hash).

Domain accounts on SSH: NetExec does not add a domain to SSH user names, so
the notes append `@<domain>` to each entry of the user list. The SSH and FTP
protocols in NetExec have no `-d` option at all.

### Web login forms

Hydra's `http-post-form` and `http-get-form` modules take one argument made of
three colon-separated parts:

| Part | Example shape | Meaning |
|---|---|---|
| Path | `/<login-path>` | Where the form posts |
| Body | `<user-field>=^USER^&<pass-field>=^PASS^` | Request body; Hydra replaces `^USER^` and `^PASS^` |
| Condition | `<failure-text>` or `S=<success-text>` | Text that marks a failed attempt (default) or, with `S=`, a successful one |

`http-get` (used in the source for HTTP Basic authentication) instead sends
the credentials in the `Authorization` header to a path that answers
`401 Unauthorized` with a `WWW-Authenticate: Basic` header.

Modern forms often defeat this approach: anti-CSRF tokens change on every
page load, rate limits and CAPTCHAs appear after a few failures, and
single-page applications post JSON to an API rather than a form. Testing
those needs an intercepting proxy and a session-aware script.

### Wordlists

The notes list the wordlists they use most. Paths are those of a Kali Linux
installation:

| Purpose | List | Path in the notes |
|---|---|---|
| Passwords (cracking and guessing) | rockyou | `/usr/share/wordlists/rockyou.txt` (shipped compressed as `rockyou.txt.gz`) |
| User names for Kerberos enumeration and spraying | xato-net 10 million usernames | `/usr/share/seclists/Usernames/xato-net-10-million-usernames.txt` |
| User names for RDP spraying | dirb `names.txt` | `/usr/share/wordlists/dirb/others/names.txt` |
| DNS subdomains | subdomains-top1million-20000 | `/usr/share/wordlists/seclists/Discovery/DNS/subdomains-top1million-20000.txt` |
| SNMP community strings | common-snmp-community-strings-onesixtyone | `/usr/share/wordlists/seclists/Discovery/SNMP/common-snmp-community-strings-onesixtyone.txt` |
| Web directories | directory-list-2.3-medium, dirb `common.txt` and `big.txt` | `/usr/share/wordlists/dirbuster/`, `/usr/share/dirb/wordlists/` |
| Web files | raft-medium-files | `/usr/share/wordlists/seclists/Discovery/Web-Content/raft-medium-files.txt` |

rockyou is a list of real passwords leaked in a 2009 breach. It is the
standard benchmark list, but it is personal data: keep it off shared systems
and out of reports.

## Relevant tools

| Tool | Use here |
|---|---|
| [THC Hydra](tool:thc-hydra) | Online guessing for network protocols and web forms |
| [NetExec](tool:netexec) | Credential checks and spraying over SMB, WinRM, RDP, SSH, FTP, LDAP and MSSQL |
| [CrackMapExec](tool:crackmapexec) | Used in the OSCP notes; no longer maintained, NetExec continues it |
| [Kerbrute](tool:kerbrute) | Kerberos-based user enumeration and spraying (see Active Directory) |
| [Crowbar](tool:crowbar) | RDP, VNC and SSH-key guessing |
| [SecLists](tool:seclists) | User name, password and default-credential lists |
| [CeWL](tool:cewl) | Builds a wordlist from words on the target's own website |

## Safe technical references

Read the domain's lockout policy before planning any authorized test. The
threshold, observation window and duration decide whether a test is safe at
all:

```powershell class=assessment
Get-ADDefaultDomainPasswordPolicy | Select-Object LockoutThreshold, LockoutObservationWindow, LockoutDuration, MinPasswordLength, ComplexityEnabled
```

```powershell class=assessment
Get-ADFineGrainedPasswordPolicy -Filter * | Select-Object Name, Precedence, LockoutThreshold, AppliesTo
```

The same values from any domain member, without the AD module:

```powershell class=administration
net accounts /domain
```

Find the sources of failed Windows logons in the last hour. Event 4625 holds
the client address in its `IpAddress` field:

```powershell class=defensive
Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4625; StartTime=(Get-Date).AddHours(-1)} |
  ForEach-Object { ([xml]$_.ToXml()).Event.EventData.Data | Where-Object Name -eq 'IpAddress' | Select-Object -ExpandProperty '#text' } |
  Group-Object | Sort-Object Count -Descending | Select-Object -First 10 Count, Name
```

Failed SSH logins on a Linux server (the unit is `ssh` on Debian and Ubuntu,
`sshd` on Red Hat family systems):

```bash class=defensive
sudo journalctl -u ssh --since "1 hour ago" | grep -E "Failed password|Invalid user"
```

```bash class=defensive
sudo lastb -n 20
```

Clients collecting `401` responses from a web server (combined log format,
where field 9 is the status code):

```bash class=defensive
awk '$9 == 401 {print $1}' <access-log> | sort | uniq -c | sort -rn | head
```

## Important parameters

| Option | Tool | Meaning |
|---|---|---|
| `-l <user>` / `-L <file>` | Hydra | One login, or a file of logins |
| `-p <pass>` / `-P <file>` | Hydra | One password, or a file of passwords |
| `-C <file>` | Hydra | `login:pass` pairs instead of `-L`/`-P` |
| `-s <port>` | Hydra | Non-default port |
| `-t <n>` | Hydra | Parallel tasks per target (default 16) |
| `-f` | Hydra | Stop after the first valid pair |
| `-u` | Hydra | Loop over users first: try one password on every user before the next password |
| `service://host[:port]` | Hydra | Target and module, for example `ssh://`, `ftp://`, `rdp://`, `mysql://` |
| `-u`, `-p`, `-H` | NetExec | User, password and NT hash; each accepts a file |
| `-d <domain>` / `--local-auth` | NetExec | Domain for the login, or local accounts on each target (SMB, WinRM, RDP, LDAP, MSSQL; not SSH or FTP) |
| `--continue-on-success` | NetExec | Keep going after a valid login instead of stopping |
| `--no-bruteforce` | NetExec | Pair user and password files line by line |
| `--ufail-limit`, `--fail-limit`, `--gfail-limit` | NetExec | Stop after this many failures per user, per host, or in total |
| `--jitter <interval>` | NetExec | Random delay between authentications |

## Common mistakes

- Starting without the lockout policy. A single brute-force run can lock
  every account it touches, which is a denial of service.
- Calling a run "spraying" when it passes a password list and a user list
  with `--continue-on-success`. That is every password for every user.
- Running `crackmapexec smtp` or `pop3`, as in the OSCP spraying notes:
  neither CrackMapExec nor NetExec has those protocols (NetExec 1.5.1 offers
  nfs, ldap, ftp, ssh, mssql, smb, wmi, winrm, vnc and rdp). Mail logins need
  a different tool, such as Hydra's `smtp` and `pop3` modules.
- Passing the user list as the password list (the OSEP RDP example uses
  `-p "[USERS_LIST].txt"`), and passing `-d` to NetExec's FTP and SSH
  protocols, which do not accept it (as in both notes).
- Leaving Hydra at 16 tasks against SSH, so that connections are refused and
  valid passwords are reported as failures.
- Using the default failure string for a web form without checking it against
  a real failed response; a page that never contains the string makes every
  guess look successful.
- Testing local accounts with a domain login and reading "failed" as "wrong
  password" (use `--local-auth` for local accounts).

## Detection opportunities

| Source | Signal |
|---|---|
| Windows 4625 | Failed logons; `Status`/`SubStatus` `0xC000006A` wrong password, `0xC0000064` unknown user, `0xC0000234` locked out |
| Domain controller 4771 | Kerberos pre-authentication failed, failure code `0x18` (bad password) |
| Domain controller 4776 | NTLM credential validation; error `0xC000006A` for wrong passwords |
| Windows 4740 | Account locked out, with the caller computer name |
| Linux `auth.log` / journal | `Failed password`, `Invalid user`, `maximum authentication attempts exceeded` |
| Web and API logs | Bursts of `401`/`403`, or of `200` responses to the login path with the same response size |

Spraying looks different from brute force: few failures per account, many
accounts per source, and rounds spaced to fit the lockout window. Alert on
the number of distinct accounts failing from one source, not only on
failures per account.

## Mitigation

- Require multi-factor authentication, preferably phishing-resistant, on
  every remotely reachable login (VPN, RDP gateways, webmail, SSH bastions).
- Set an account lockout threshold; Microsoft's current security baseline
  recommends 10. Use smart lockout for cloud identities.
- Block common and breached passwords at password change (NIST SP 800-63B;
  Microsoft Entra Password Protection on-premises).
- Do not expose RDP, WinRM, SMB, SSH or database ports to the internet; put
  them behind a VPN or bastion.
- Use key-only SSH (`PasswordAuthentication no`) and rate limiting such as
  fail2ban on services that must accept passwords.
- Add rate limits, CAPTCHAs after repeated failures and credential-stuffing
  defenses to web logins (OWASP cheat sheets in the references).
