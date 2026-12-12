---
title: File upload vulnerabilities
description: How file uploads become code execution — client-side checks, extension blocklists and allowlists, handler and .htaccess overrides, content-type and magic-byte checks, metadata and file-name injection, web shells through CMS admin features — and how to find and prevent them.
class: sensitive
status: unverified
related:
  - web-security/index
  - web-security/file-inclusion
  - web-security/command-injection
  - web-security/cross-site-scripting
  - information-gathering/web-enumeration
  - post-exploitation/shells
references:
  - cwe-434
  - owasp-cs-upload
  - portswigger-upload
  - attack-t1505-003
  - attack-t1190
  - apache-mod-mime-multiext
  - apache-allowoverride
  - ms-naming-files
  - ms-ntfs-ads
  - wordpress-hardening
  - wp-cli
  - owasp-crs
  - seclists
  - seclists-web-extensions
  - rioasmara-wp-reverse-shell
  - pentaroot-wp-theme
---

## Overview

An upload feature is dangerous when the server stores a file where it will be
executed, or processes it unsafely. The classic result is a web shell: a
script uploaded to the web root and then requested through the browser. Upload
flaws also lead to cross-site scripting (HTML and SVG files), command
injection (file names passed to a shell) and denial of service (large files).

## Purpose

- Understand which server behaviours turn an upload into code execution.
- Know why common validation methods fail on their own.
- Find web shells and prevent them with storage and handler configuration.

## Technical explanation

### Why uploads become code execution

Two conditions must both hold: the attacker can store a file with content the
server will interpret (PHP, ASP.NET, JSP), and the file lands in a location
where a request causes the server to execute it. Testers confirm the second by
finding where uploads are stored and how they are served. Removing either
condition stops execution.

### Client-side validation

Validation in browser JavaScript is a usability feature. It can be removed in
the browser's developer tools or skipped by sending the request directly
through an intercepting proxy, so every check must be repeated on the server.

### Extension blocklists and allowlists

- **Blocklists** fail because servers execute more extensions than developers
  list: PHP handlers are often mapped to `.phtml`, `.phar` and versioned
  extensions, and comparisons may be case-sensitive while the handler mapping
  is not. The source notes use SecLists' `web-extensions.txt` to fuzz which
  extensions are accepted.
- **Allowlists** fail when they test whether the name *contains* an allowed
  extension instead of whether it *ends with* one, so a double extension passes.
- **Apache multiple extensions.** With `AddHandler`, Apache maps a handler for
  any extension in the name, not only the last one, so `name.php.jpg` can run
  as PHP. `SetHandler` inside a `FilesMatch` anchored to the end of the name
  avoids this.

### Server configuration overrides

If an Apache upload folder allows `.htaccess` files (`AllowOverride` not set to
`None`), an uploaded `.htaccess` can map a new extension to the PHP handler.
The file then makes any upload with that extension executable.

### Content type and magic bytes

The `Content-Type` of an upload is chosen by the client. Checking file
signatures ("magic bytes", for example `GIF89a` for GIF) only verifies the
first bytes: a file can start with a valid signature and still contain script
later. Image libraries that re-encode the file are a stronger check than
reading its signature.

### Null bytes and special characters

Character tricks target differences between the validator and the file system:

- Null bytes once truncated file names in PHP before 5.3.4.
- Windows removes trailing dots and spaces from file names and supports
  alternate data streams (`name:stream`), so the stored name can differ from
  the validated one.
- URL-encoded characters may be decoded after validation.

### Metadata and file-name injection

- **Metadata.** Code placed in an image's EXIF comment (the source uses
  ExifTool) does nothing in an image viewer. It runs only if the file is later
  interpreted as script, typically through a [file inclusion](file-inclusion.md)
  flaw or a handler misconfiguration.
- **File names.** If the application passes the uploaded file name to a shell
  command (for example to move or convert it), shell metacharacters in the
  name become [command injection](command-injection.md). If it displays the
  name without encoding, it becomes stored [XSS](cross-site-scripting.md).

### Web shells through administrative features

CMS administrator features are upload features with code execution built in.
The source notes describe two WordPress cases: editing a theme template (for
example the 404 page) in the built-in editor to add PHP, and installing a
plugin packaged with a reverse shell, which tools such as
`malicious-wordpress-plugin` and `Pwn_Wordpress` automate. Both require an
administrator session, so they usually follow weak or default credentials, or
XSS against an administrator.

## Relevant tools

| Tool | Use here |
|---|---|
| [Burp Suite](tool:burp-suite) | Intercept and change upload requests |
| [ffuf](tool:ffuf) | Fuzz accepted extensions |
| [SecLists](tool:seclists) | `Discovery/Web-Content/web-extensions.txt` |
| [ExifTool](tool:exiftool) | Read (or, in the source, write) image metadata |
| [WP-CLI](tool:wp-cli) | Verify WordPress core and plugin integrity, list administrators |
| [malicious-wordpress-plugin](tool:malicious-wordpress-plugin), [Pwn_Wordpress](tool:pwn_wordpress) | Malicious plugin generators (listed without usage) |
| [revshells](tool:revshells), [msfvenom](tool:msfvenom) | Payload generators the source pairs with uploads (listed without usage) |

## Safe technical references

Find files in an upload folder whose names suggest server-side script or
configuration overrides (`<upload-dir>` is the folder):

```bash class=defensive
find <upload-dir> -type f \( -iname '*.php*' -o -iname '*.phtml' -o -iname '*.phar' -o -iname '*.asp*' -o -iname '*.jsp*' -o -name '.htaccess' \)
```

Find PHP open tags inside any uploaded file, including images (`-a` treats
binary files as text):

```bash class=defensive
grep -rlaE '<\?(php|=)' <upload-dir>
```

Read the metadata fields most often used to hide code:

```bash class=defensive
exiftool -Comment -UserComment -ImageDescription <file>
```

Check the real type of a file rather than its extension:

```bash class=administration
file --mime-type <file>
```

On WordPress, compare core and plugin files with the published checksums and
review administrator accounts:

```bash class=defensive
wp core verify-checksums
```

```bash class=defensive
wp plugin verify-checksums --all
```

```bash class=defensive
wp user list --role=administrator
```

## Important parameters

| Setting | Recommended | Why |
|---|---|---|
| Upload storage | Outside the web root, or a separate domain | Uploaded files cannot be requested as scripts |
| Apache `AllowOverride` | `None` for upload folders | Uploaded `.htaccess` files are ignored |
| Handler mapping | Execute only exact, anchored extensions; no handlers in upload folders | Stops double-extension and new-extension tricks |
| WordPress `DISALLOW_FILE_EDIT` | `true` in `wp-config.php` | Removes the theme and plugin editors |
| Upload size limits | Set in the server and the application | Limits storage exhaustion |

## Common mistakes

- Relying on the browser's checks, the `Content-Type` header or magic bytes
  alone.
- The source says Windows file names are case-sensitive. NTFS is
  case-insensitive (it preserves case); the issue is a filter that compares
  case-sensitively while the server maps handlers case-insensitively.
- Expecting EXIF-embedded code to execute on its own. It needs an inclusion
  flaw or a handler that interprets the image.
- Leaving test shells on the server. Record every uploaded file and delete it
  at the end of the test, as agreed with the owner.

## Detection opportunities

- File-integrity monitoring on web roots and upload folders: new `.php`,
  `.aspx`, `.jsp` or `.htaccess` files.
- Web server or application pool processes (`apache2`, `httpd`, `nginx`,
  `php-fpm`, `w3wp.exe`) spawning shells such as `sh`, `bash`, `cmd.exe` or
  `powershell.exe` (Sysmon event 1, Windows event 4688, auditd `execve`).
- Requests to files under upload paths with query strings such as `cmd=`.
- WAF rules for script uploads (OWASP CRS rule group 933).
- CMS audit logs: theme-editor saves, plugin uploads and activations.

## Mitigation

- Allowlist extensions and validate that the name ends with one; re-encode
  images server-side.
- Rename uploads to random names, store them outside the web root and serve
  them through a handler that sets `Content-Type` and
  `Content-Disposition: attachment`.
- Remove script handlers and `.htaccess` processing from upload folders.
- Scan uploads with antivirus or content-disarm tools.
- On CMSs, set `DISALLOW_FILE_EDIT`, require multi-factor authentication for
  administrators and keep plugins updated.
