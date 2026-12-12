---
title: File inclusion (LFI and RFI)
description: Local and remote file inclusion in PHP applications — traversal filter weaknesses, PHP stream wrappers, how log and environment poisoning turn inclusion into code execution, commonly targeted files, and the PHP settings, logs and code changes that prevent it.
class: sensitive
status: unverified
related:
  - web-security/index
  - web-security/file-upload
  - web-security/command-injection
  - information-gathering/web-enumeration
  - information-gathering/mail-services
  - credentials/credential-hunting
references:
  - cwe-98
  - cwe-22
  - cwe-94
  - portswigger-traversal
  - owasp-wstg
  - php-filesystem-ini
  - php-open-basedir
  - php-wrappers
  - owasp-crs
  - attack-t1190
  - attack-t1083
  - attack-t1505-003
  - seclists
  - payloadsallthethings
  - seclists-lfi-jhaddix
  - seclists-webroot-linux
  - seclists-webroot-windows
---

## Overview

File inclusion happens when user input decides which file the server loads.
In PHP, `include` and `require` execute the loaded file as PHP, so control of
the path can mean code execution, not only file disclosure. Local file
inclusion (LFI) loads files already on the server; remote file inclusion (RFI)
loads a file from a URL.

## Purpose

- Understand why inclusion is more dangerous than plain file reading.
- Know which PHP settings and wrappers make each variant possible.
- Know what LFI leaves in logs and how to prevent it in code and configuration.

## Technical explanation

### How file inclusion happens

A typical vulnerable pattern takes a page or language name from the query
string and builds a path from it. If the value is not mapped to a fixed list,
traversal sequences (`../`) walk out of the intended folder. Three outcomes are
possible, depending on the function used:

| Function family | Result of a controlled path |
|---|---|
| `include`, `require` (PHP) | File is executed as PHP; non-PHP content is printed |
| `readfile`, `file_get_contents` | File content is disclosed but not executed |
| Template or view loaders | Depends on the framework; often limited to one folder |

### Finding inclusion parameters

The source notes fuzz parameter names and values with wordlists: candidate
parameter names, traversal lists such as `LFI-Jhaddix.txt` and default web-root
lists from SecLists, and server log and configuration paths. The number of
`../` segments needed depends on how deep the application folder is.

### Traversal filter bypasses

Filters that try to remove traversal sequences fail in predictable ways, which
is why they are not a fix:

- Stripping `../` once, rather than until none remain, leaves a new `../`
  behind when sequences are nested.
- Checking the raw input but decoding it later lets URL-encoded or
  double-encoded sequences through.
- Appending a fixed extension (`.php`) was historically defeated by null bytes;
  PHP 5.3.4 and later reject paths containing null bytes.
- Requiring a fixed prefix folder does not stop traversal after the prefix.

### PHP wrappers

PHP's stream wrappers change how a path is read. They matter because an
inclusion parameter accepts them too:

| Wrapper | Effect | Requires |
|---|---|---|
| `php://filter` | Applies filters such as Base64 or ROT13 before inclusion, so PHP source is returned as text instead of executing | Nothing extra |
| `data://` | Treats inline data as the file content | `allow_url_include=On` |
| `php://input` | Uses the request body as the file content | `allow_url_include=On` |
| `expect://` | Runs a command | The PECL `expect` extension, rarely installed |
| `zip://`, `phar://` | Reads a file inside an archive, often an uploaded one | Archive on disk |

`php://filter` is the usual way testers read configuration files and source
code through an LFI without executing them.

### From inclusion to code execution

LFI becomes code execution when the attacker can place PHP code in any file the
web server can read and then include that file. The source notes describe
several such files:

- **Web server access and error logs.** Requests are logged verbatim, including
  the user agent; on Linux `/var/log/apache2/access.log` is readable by the web
  user only on misconfigured systems.
- **Authentication logs.** SSH logs the user name of failed logins to
  `/var/log/auth.log`, which is normally readable only by root and `adm`.
- **Mail spools.** Mail sent through a local SMTP server to a system user lands
  in that user's spool file.
- **`/proc/self/environ`.** On old CGI-based PHP setups the process environment
  contained request headers; modern PHP-FPM and module setups do not expose
  this.

Each case is a chain of two flaws: the inclusion and a readable file whose
content the attacker controls. Removing either breaks it.

### Remote file inclusion

If `allow_url_include` is on, an `include` of an `http://` or `ftp://` URL
fetches and runs remote code. The setting has been off by default since PHP
5.2 and is deprecated since PHP 7.4, so RFI is mostly found on legacy systems.
On Windows servers, UNC paths (`\\host\share\file`) are opened through SMB,
which `allow_url_include` does not control, so remote inclusion can still be
possible there.

### Files commonly targeted

| System | File | Why it matters |
|---|---|---|
| Linux | `/etc/passwd` | Confirms the flaw; lists users and home folders |
| Linux | `/etc/hosts`, `/etc/apache2/sites-available/*.conf` | Internal names, virtual hosts, web roots |
| Linux | `wp-config.php` and other application configs | Database credentials |
| Linux | `/home/<user>/.ssh/id_rsa`, `.bash_history` | Keys and commands, if the web user can read them |
| Linux | Web server access and error logs | Poisoning targets (see above) |
| Windows | `C:\Windows\System32\drivers\etc\hosts` | Confirms the flaw on Windows |
| Windows | `C:\xampp\php\php.ini`, `C:\xampp\apache\logs\access.log` | PHP settings and poisoning targets on XAMPP |
| Windows | `C:\Apache\conf\httpd.conf` | Web server configuration |

The source also lists `/etc/shadow`, `C:\Windows\System32\config\SAM`,
`NTUSER.DAT` and `Security.evtx`. See Common mistakes: these are normally not
readable by a web server process.

## Relevant tools

| Tool | Use here |
|---|---|
| [ffuf](tool:ffuf) | Fuzz parameter names and traversal values |
| [wfuzz](tool:wfuzz) | Same, with payload encoders |
| [Burp Suite](tool:burp-suite) | Manual testing and replay |
| [SecLists](tool:seclists) | LFI and web-root wordlists |
| [LFISuite](tool:lfisuite) | Automated LFI exploitation (listed without usage) |
| RFIScanner | Named in the source without a project link; several unrelated projects use the name, so it is not identified here |
| [smtp-user-enum](tool:smtp-user-enum) | User enumeration the source pairs with mail-spool poisoning |

## Safe technical references

Check the PHP settings that decide whether remote inclusion and URL wrappers
are possible. The command-line PHP can load a different `php.ini` from the web
server's PHP-FPM or module, so check the file the web SAPI uses (`php --ini`
lists the CLI's files):

```bash class=administration
php -i | grep -E '^(allow_url_fopen|allow_url_include|open_basedir|disable_functions) '
```

Search access logs for traversal sequences, PHP wrappers and `/proc` paths,
including URL-encoded forms:

```bash class=defensive
grep -iE '\.\./|%2e%2e(%2f|/)|\.\.%2f|php(://|%3a%2f%2f)|data(:|%3a)//|/proc/self/' <access-log>
```

Look for PHP code written into logs that LFI could include:

```bash class=defensive
grep -l '<?php' /var/log/apache2/*.log /var/log/nginx/*.log 2>/dev/null
```

## Important parameters

| Setting | Recommended | Effect |
|---|---|---|
| `allow_url_include` | `Off` (default) | Blocks `include` of URLs and `data://`/`php://input` |
| `allow_url_fopen` | `Off` unless needed | Blocks URL access in file functions |
| `open_basedir` | Application folder only | Limits which paths PHP can open |
| `display_errors` | `Off` in production | Stops path disclosure in error messages |
| Log permissions | Not readable by the web user | Breaks log-poisoning chains |

## Common mistakes

- Expecting `/etc/shadow`, the Windows SAM or `NTUSER.DAT` through LFI. The
  shadow file is root-only, and the SAM and loaded `NTUSER.DAT` hives are locked
  while Windows runs. A hit means the web server runs with far too much
  privilege, which is itself a finding.
- Copying the source's log paths verbatim: `/etc/httpd/logs/acces_log` is
  misspelled (`access_log`).
- Assuming RFI is possible because `allow_url_fopen` is on. Inclusion of URLs
  also needs `allow_url_include`.
- Poisoning a log, then failing to include it, and leaving broken PHP in the
  log so that later inclusions fail. Plan poisoning tests with the system owner.
- Testing `/proc/self/environ` on modern stacks where it never contains
  request data.

## Detection opportunities

- OWASP CRS rule groups 930 (local file inclusion), 931 (remote file inclusion)
  and 933 (PHP injection).
- Access-log searches for traversal and wrappers (above), and responses with
  unusual sizes for the same page parameter.
- File-access auditing (auditd watches) on `/etc/passwd`, configuration files
  and logs read by the web server user.
- PHP code appearing in log files or mail spools.
- Outbound HTTP, FTP or SMB connections from the web server (RFI).

## Mitigation

- Never build include paths from user input. Map an identifier to a fixed list
  of files on the server.
- If paths must be dynamic, resolve them (`realpath`) and verify they stay
  inside the intended folder.
- Keep `allow_url_include` off and set `open_basedir`.
- Run the web server with a dedicated low-privilege account; keep logs and
  home folders unreadable to it.
- Block outbound connections from web servers that do not need them.
- Use a WAF as an additional layer, not as the fix.
