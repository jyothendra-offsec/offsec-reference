---
title: OS command injection
description: How input reaches an operating-system shell, the shell operators involved, telling cmd.exe from PowerShell, why blocklist filters and obfuscation tools defeat naive defenses, and how to fix it with shell-free APIs, input validation and process monitoring.
class: sensitive
status: unverified
related:
  - web-security/index
  - web-security/file-upload
  - web-security/file-inclusion
  - defense-evasion/payloads-and-frameworks
  - post-exploitation/shells
  - post-exploitation/file-transfer
references:
  - cwe-78
  - cwe-88
  - owasp-cs-cmdi
  - owasp-cs-input
  - portswigger-cmdi
  - php-escapeshellarg
  - attack-t1059
  - attack-t1059-003
  - attack-t1059-004
  - attack-t1059-001
  - attack-t1027
  - attack-t1190
  - owasp-crs
  - man-auditctl
  - man-ausearch
  - ms-event-4688
  - ms-sysmon
---

## Overview

Command injection happens when an application builds an operating-system
command from user input and runs it through a shell. Shell metacharacters in
the input end the intended command and start new ones, which run with the
privileges of the application.

## Purpose

- Recognise code patterns that pass input to a shell.
- Understand the shell features involved and why filters fail.
- Prevent it in code and detect it on the host.

## Technical explanation

### How command injection happens

The source notes give two vulnerable patterns that create a file named after a
request parameter:

```php class=lab-concept
<?php
// Vulnerable: the parameter is inserted into a shell command
if (isset($_GET['filename'])) {
    system("touch /tmp/" . $_GET['filename'] . ".pdf");
}
```

```javascript class=lab-concept
// Vulnerable: exec() runs the string through /bin/sh
app.get("/createfile", function (req, res) {
    child_process.exec(`touch /tmp/${req.query.filename}.txt`);
});
```

Both pass a single string to a shell. The fix is to not use a shell at all:
validate the value and call the file-system API (or run the program with an
argument list):

```javascript class=defensive
const fs = require("fs/promises");
const path = require("path");

app.get("/createfile", async (req, res) => {
    const name = String(req.query.filename ?? "");
    if (!/^[A-Za-z0-9_-]{1,64}$/.test(name)) return res.status(400).end();
    await fs.writeFile(path.join("/tmp", name + ".txt"), "", { flag: "a" });
    res.status(204).end();
});
```

```python class=defensive
import ipaddress
import subprocess

def ping(host: str) -> str:
    ip = ipaddress.ip_address(host)  # raises ValueError for anything else
    result = subprocess.run(["ping", "-c", "1", str(ip)],
                            capture_output=True, text=True, timeout=10)
    return result.stdout
```

### Shell operators

These operators are ordinary shell syntax. Knowing them explains why a single
unescaped character is enough, and what to look for in logs:

| Operator | Meaning | Shells |
|---|---|---|
| `;` | Run the next command | sh/bash, PowerShell (not cmd.exe) |
| New line (`%0a`) | Run the next command | sh/bash, PowerShell |
| `&` | Background the first command (sh) or run both in sequence (cmd.exe) | sh/bash, cmd.exe |
| `\|` | Pipe output of the first into the second | All |
| `&&` | Run the second if the first succeeds | sh/bash, cmd.exe, PowerShell 7 |
| `\|\|` | Run the second if the first fails | sh/bash, cmd.exe, PowerShell 7 |
| `` `...` ``, `$(...)` | Command substitution | sh/bash (`$(...)` is also a PowerShell subexpression) |

### Telling cmd.exe from PowerShell

On Windows the same injection behaves differently depending on whether the
application calls `cmd.exe` or PowerShell. The source uses a short polyglot
command that prints `CMD` or `PowerShell` depending on which interpreter
parses it, so the tester knows which syntax applies.

### Why blocklist filters fail

Applications that block characters or words, rather than avoiding the shell,
are bypassed because shells offer many equivalent spellings. The source
covers these families:

- **Whitespace**: tabs, the shell's field-separator variable and brace
  expansion produce word breaks without a space character.
- **Path separators**: slices of environment variables that contain `/` or `\`
  produce the character without typing it.
- **Blocked command names**: characters the shell ignores (quotes, a
  backslash or `$@` in bash, `^` in cmd.exe) split a word so it no longer
  matches the blocklist.
- **Reversed and encoded commands**: the command is stored reversed or
  Base64-encoded and decoded at run time.

Every family produces command lines that look unusual, which is useful for
detection.

### Obfuscation tools

Bashfuscator (bash) and Invoke-DOSfuscation (cmd.exe) automate these
transformations. They are described here only so their output can be
recognised: long command lines, nested decoders, many quotes or carets, and
heavy use of variable substrings.

### After injection

The source's Windows example uses the injection to download and run
`powercat.ps1` for a reverse shell. Download cradles and reverse shells are
covered conceptually in [File transfer](../post-exploitation/file-transfer.md)
and [Shells](../post-exploitation/shells.md).

## Relevant tools

| Tool | Use here |
|---|---|
| [Burp Suite](tool:burp-suite) | Find and test injectable parameters |
| [Bashfuscator](tool:bashfuscator) | Bash obfuscation (described, not reproduced) |
| [Invoke-DOSfuscation](tool:invoke-dosfuscation) | cmd.exe obfuscation (described, not reproduced) |
| [powercat](tool:powercat) | PowerShell netcat clone the source loads after injection |

## Safe technical references

Record every program executed by the web server account with auditd
(`<web-uid>` is the numeric ID of the web server user, for example `33` for
`www-data` on Debian and Ubuntu), then review the events:

```bash class=defensive
sudo auditctl -a always,exit -F arch=b64 -S execve -F euid=<web-uid> -k web_exec
```

```bash class=defensive
sudo ausearch -k web_exec -i
```

On Windows, enable the "Audit Process Creation" advanced audit subcategory so
event 4688 is written, and add command lines to it through Group Policy:
Computer Configuration → Administrative Templates → System → Audit Process
Creation → "Include command line in process creation events". Then look for `cmd.exe` or `powershell.exe` whose parent is `w3wp.exe`,
`httpd.exe`, `php-cgi.exe` or `java.exe`.

## Important parameters

| Approach | Notes |
|---|---|
| Library API instead of a command | File operations, archiving, DNS lookups and pings all have library equivalents |
| Argument list without a shell | `subprocess.run([...])`, `execFile`, `ProcessBuilder`; never `shell=True` with input |
| Allowlist validation | Exact formats (IP address, numeric ID, fixed choice) |
| `escapeshellarg` (PHP) | Last resort; quotes one argument but does not stop option injection (an argument starting with `-`) |

## Common mistakes

- Escaping instead of removing the shell. Quoting rules differ between shells
  and platforms.
- Forgetting argument injection: even without a shell, an argument that
  begins with `-` can change the program's behaviour. Put `--` before
  user-supplied arguments where the program supports it.
- Testing with commands that change the system. Confirm with harmless output
  such as the current user name, or with a time delay agreed with the owner.
- Treating PowerShell and cmd.exe syntax as interchangeable; `;` does nothing
  in cmd.exe.

## Detection opportunities

- Web server, application server or database processes spawning shells or
  interpreters (`sh`, `bash`, `cmd.exe`, `powershell.exe`): Sysmon event 1,
  Windows event 4688, auditd `execve` records.
- Command lines with heavy obfuscation: many carets or quotes, variable
  substrings, Base64 decoding, reversed strings.
- Outbound connections from web servers right after such processes start.
- WAF rule group 932 (remote command execution) in OWASP CRS.

## Mitigation

- Avoid calling the operating system from web requests; use libraries.
- When a program must run, pass an argument list without a shell and validate
  each argument against an allowlist.
- Run the application with a low-privilege account and confine it with
  AppArmor, SELinux or Windows application control.
- Restrict outbound network access from servers.
- Monitor process creation from web-facing services.
