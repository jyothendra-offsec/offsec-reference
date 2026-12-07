---
title: Credential hunting in files and histories
description: Where credentials are left in plain text on Windows and Linux hosts — configuration and deployment files, unattended-setup answer files, PowerShell and shell histories, password manager databases, VNC settings, mail spools and private keys — with read-only searches that report locations rather than secrets, and how to clean them up.
class: assessment
status: unverified
related:
  - credentials/index
  - credentials/password-cracking
  - credentials/windows-credential-stores
  - windows-security/enumeration
  - linux-security/enumeration
  - privilege-escalation/windows-checklist
  - privilege-escalation/linux-checklist
references:
  - attack-t1552
  - attack-t1552-001
  - attack-t1552-002
  - attack-t1552-004
  - attack-t1555-005
  - ms-about-psreadline
  - ms-setup-automation
  - owasp-cs-password-storage
  - cwe-798
---

## Overview

Credentials end up in files because people and tools need them non-interactively:
a web application's database connection string, a script that maps a drive,
a deployment answer file, a command typed with a password on the command line
and saved to history. Finding them needs only read access, which is why
credential hunting is one of the first steps after gaining a foothold, and
why it belongs in every configuration review. The source notes collect file
searches for Windows (PowerShell and `findstr`), PowerShell history,
deployment files, VNC configuration and Linux dot-files.

## Purpose

- Know where plaintext and weakly protected credentials typically sit.
- Search for them in a way that records where a secret is without copying
  the secret itself into notes, terminals or reports.
- Give administrators a concrete clean-up list.

## Technical explanation

### Searching Windows file systems

The notes search with `Get-ChildItem -Recurse -Include <patterns>` from
`C:\Users`, from the root of `C:` (for KeePass `.kdbx` databases) and from
application folders such as `C:\xampp` (`*.txt`, `*.ini`). Other searches in
the same section look for backup and temporary copies (`*.bak`, `*.old`,
`*.tmp`), scripts and executables in user profiles (`*.exe`, `*.bat`,
`*.ps1`), large files, and files or folders whose permissions mention
SYSTEM, Administrators or Users. The permission searches belong to
privilege-escalation analysis (see [Windows enumeration](../windows-security/enumeration.md));
note that a `-like "*Users*"` match also catches `Authenticated Users` and
`Domain Users`, and `*Write*` matches every right that contains the word.

From `cmd.exe` the notes use `findstr /si password` over `*.txt`, `*.xml` and
`*.ini`, `findstr /spin "password" *.*` over everything, and
`dir /s *pass* == *cred* == *vnc* == *.config*` for file names. `cmd.exe`
treats `=` as a separator in that command, so the `==` is equivalent to a
space.

### PowerShell history

`Get-History` shows only the current session. PSReadLine, loaded by default
in Windows PowerShell 5.1 and PowerShell 7, also writes every command to a
per-user file, usually
`%APPDATA%\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt`;
`(Get-PSReadLineOption).HistorySavePath` prints the exact path. Commands such
as `ConvertTo-SecureString '<password>' -AsPlainText`, `net use` with a
password, or connection strings passed to scripts stay in that file. The
notes loop over every profile under `C:\Users` and print each history file,
which needs administrative rights for other users' profiles.

PSReadLine tries to keep lines that look sensitive (for example ones
containing `password`, `asplaintext` or `token`) out of the saved file, but
the filter is a heuristic, and secrets passed in other forms are still
written.

### Deployment and configuration files

Unattended Windows installations read an answer file (`Unattend.xml`,
`Autounattend.xml`, or `sysprep.xml`/`sysprep.inf` on older systems) that
can hold the local administrator password and domain-join credentials.
Windows Setup caches the answer file in `%WINDIR%\Panther` and removes
sensitive data from that cached copy, but copies left elsewhere (the root of
the system drive, `%WINDIR%\Panther\Unattend`, a `sysprep` folder or a
deployment share) keep whatever they contained. Passwords in answer files
are at most Base64-encoded, which is not protection.

Other common locations: `web.config` and `appsettings.json` connection
strings, PHP configuration files such as `config.php`, XAMPP and WAMP folders,
scheduled-task scripts, logon scripts on `SYSVOL` (see [Group Policy](../active-directory/group-policy.md) for the
`cpassword` issue), and backup copies of all of these.

### VNC and application settings

The notes search for `vnc.ini` and `ultravnc.ini`. VNC servers store their
connection password encrypted with a fixed DES key that is published in VNC
source code, so a stored VNC password is as good as plaintext to anyone who
can read the file or registry value. Many other applications (FTP clients,
database tools, remote-desktop managers) store saved passwords in a
reversible form in the user profile.

Password manager databases (`.kdbx`) are encrypted, but finding one tells you
where the valuable secrets are, and a weak master password can be attacked
offline (see [Password cracking](password-cracking.md#protected-files)).

### Linux files and histories

The notes check:

- web application configuration (`config.php` and similar) for database
  credentials, then test those passwords for reuse on system accounts;
- dot-files in home directories: `.bashrc`, `.bash_profile`, `.bash_history`,
  `.mysql_history`, the `.ssh` directory (private keys, `known_hosts`,
  `authorized_keys`) and encrypted files the user keeps;
- mail spools in `/var/mail` and `/var/spool/mail`;
- weak or reused passwords: the user name as password, the user name with a
  digit, `root`, `admin`, `qwerty`, `password`.

The earlier repository page (`privilege-escalation/linux-privesc.md` §12 and
§14) adds:

- client credential files in home directories: `~/.aws/credentials` (cloud
  access keys), `~/.git-credentials` (Git's plaintext credential store),
  `~/.netrc` (FTP and HTTP client logins) and `~/.pgpass` (PostgreSQL);
- application configuration under web roots, for example WordPress's
  `wp-config.php`, and `.env` files used by many frameworks;
- backup and editor copies of configuration files (`*.bak`, `*.old`,
  `*.save`, `*~`), which often keep a password after the original was fixed;
- KeePass databases (`*.kdbx`) and VPN profiles (`*.ovpn`), which can embed
  certificates and passwords;
- blank or reused database passwords for local `root` and `postgres`
  accounts (see [Default credentials](default-credentials.md)).

LinEnum's keyword search (`-k <keyword>` with `-t` for thorough tests) does
the configuration-file part automatically. SSH keys and agents are covered in
[SSH security](../linux-security/ssh-security.md), and automation secrets in
[DevOps tooling](../linux-security/devops-tooling.md).

### Using found credentials

The notes switch to a found account with `runas /user:<domain>\<user> cmd`,
which prompts for the password. Every found password should also be tested
for reuse on other accounts and services, within the rules of engagement,
because reuse turns one leaked password into many accounts.

## Relevant tools

| Tool | Use here |
|---|---|
| [LinEnum](tool:linenum) | Linux enumeration script with a keyword search for credentials |
| [linPEAS](tool:linpeas) / [winPEAS](tool:winpeas) | Broad enumeration scripts that include credential-file checks |
| [Seatbelt](tool:seatbelt) | Windows host survey, including saved-credential locations |
| [SharpUp](tool:sharpup) | Windows privilege-escalation checks, including unattended-install files |
| [Gitleaks](tool:gitleaks) | Defensive secret scanning of repositories and folders |
| [kpcli](tool:kpcli) | Opens KeePass databases once the master password is known |

## Safe technical references

The searches below print **where** a match is, not the matching line, so
secrets do not end up in terminal scrollback or notes. Run them only on hosts
in scope, or on your own systems as an audit.

List candidate files in user profiles, including KeePass databases:

```powershell class=assessment
Get-ChildItem -Path C:\Users -Include *.kdbx,*.config,*.ini,*.xml,*.txt -File -Recurse -ErrorAction SilentlyContinue |
  Select-Object FullName, Length, LastWriteTime
```

Report files that contain the word "password" in a folder, one hit per file:

```powershell class=assessment
Get-ChildItem -Path <folder> -Include *.config,*.ini,*.xml,*.txt -File -Recurse -ErrorAction SilentlyContinue |
  Select-String -Pattern 'password' -List | Select-Object Path, LineNumber
```

The same from `cmd.exe` (`/m` prints file names only):

```cmd class=assessment
findstr /s /i /m password *.xml *.ini *.txt *.config
```

Show this user's PSReadLine history path, and which profiles have a history
file at all:

```powershell class=assessment
(Get-PSReadLineOption).HistorySavePath
```

```powershell class=assessment
Get-ChildItem -Path C:\Users\*\AppData\Roaming\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt -ErrorAction SilentlyContinue |
  Select-Object FullName, Length, LastWriteTime
```

Check for leftover unattended-setup files:

```powershell class=assessment
$candidates = 'C:\sysprep.inf', 'C:\sysprep\sysprep.xml', 'C:\unattend.xml',
  "$env:WINDIR\Panther\Unattend.xml", "$env:WINDIR\Panther\Unattended.xml",
  "$env:WINDIR\Panther\Unattend\Unattend.xml", "$env:WINDIR\Panther\Unattend\Unattended.xml",
  "$env:WINDIR\System32\Sysprep\unattend.xml"
$candidates | Where-Object { Test-Path $_ }
```

On Linux, list files under common configuration and application paths that
mention a password, private key files, and history files:

```bash class=assessment
grep -rIl -i 'password' /etc /var/www /opt 2>/dev/null
```

```bash class=assessment
grep -rlE -e '-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----' /home /root /etc /opt 2>/dev/null
```

```bash class=assessment
ls -la /home/*/.bash_history /home/*/.mysql_history /root/.bash_history /var/mail /var/spool/mail 2>/dev/null
```

Client credential files, application `.env` files, backup copies,
password-manager databases and VPN profiles (names only):

```bash class=assessment
ls -la /home/*/.aws/credentials /home/*/.git-credentials /home/*/.netrc /home/*/.pgpass 2>/dev/null
```

```bash class=assessment
find / -xdev \( -name '.env' -o -name 'wp-config.php' -o -name '*.bak' -o -name '*.old' -o -name '*.save' -o -name '*.kdbx' -o -name '*.ovpn' \) -type f 2>/dev/null
```

Scan a folder for secrets with rules tuned for keys and tokens (defensive use
on your own file shares and repositories):

```bash class=defensive
gitleaks dir -v <folder>
```

## Important parameters

| Option | Command | Meaning |
|---|---|---|
| `-Recurse`, `-Include <patterns>` | `Get-ChildItem` | Search subfolders; filter by name patterns (needs `-Recurse` or a wildcard path) |
| `-ErrorAction SilentlyContinue` | `Get-ChildItem` | Hide access-denied errors |
| `-List` | `Select-String` | Stop at the first match in each file |
| `/s`, `/i`, `/m`, `/n`, `/p` | `findstr` | Subfolders, ignore case, file names only, line numbers, skip binary files |
| `-r`, `-I`, `-l`, `-i` | `grep` | Recursive, skip binary files, file names only, ignore case |
| `-k <keyword>`, `-t` | LinEnum | Keyword to search for in configuration files; thorough tests |
| `/user:<domain>\<user>` | `runas` | Account to start the program as |

## Common mistakes

- Printing every matching line (`findstr /spin`, `Get-Content` on each
  history file). Secrets then sit in terminal logs, screenshots and notes.
  Record the path and line number, and handle the value under the engagement's
  data-handling rules.
- Searching all of `C:\` recursively during working hours on a production
  server; it is slow and generates a large burst of file reads.
- Treating an empty result in `%WINDIR%\Panther` as proof that no answer file
  exists elsewhere.
- Assuming PSReadLine never saves secrets because of its filter.
- Forgetting non-text locations: the registry (autologon values, saved
  sessions), Credential Manager and browser stores (see
  [Windows credential stores](windows-credential-stores.md)).

## Detection opportunities

- Process creation (4688, Sysmon 1) of `findstr`, `Select-String` or `grep`
  with `password`, `cred` or `pass` arguments, or recursive searches from the
  drive root.
- One process opening thousands of files across user profiles in a short
  time (EDR file telemetry).
- Reads of other users' `ConsoleHost_history.txt`, `.bash_history` or
  `.ssh` files (file auditing with SACLs; `auditctl -w <file> -p r`).
- Access to unattended-setup files and deployment shares.
- Use of decoy credentials planted in likely files (honeytokens) on any
  system.

## Mitigation

- Keep secrets out of files and command lines: use managed identities, group
  managed service accounts, a secrets vault or the platform's credential
  store, and pass secrets through prompts or environment-specific stores.
- Delete answer files after deployment and keep deployment shares
  restricted; rotate any password that was ever in one.
- Restrict permissions on configuration files to the service account that
  reads them.
- Scan repositories, shares and images for secrets in CI and on a schedule
  (Gitleaks, GitHub secret scanning).
- Clear or restrict history for administrative sessions, and avoid typing
  passwords as command arguments in the first place.
- Use strong, unique master passwords for password managers and passphrases
  on SSH keys.
