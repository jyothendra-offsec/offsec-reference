---
title: Mail services
description: Enumerate SMTP, POP3 and IMAP — banners and capabilities, user verification through VRFY and RCPT, NTLM information leaks, STARTTLS, and open-relay checks.
class: assessment
status: unverified
origin: information-gathering/information-gathering.md §4
related:
  - information-gathering/dns-enumeration
  - initial-access/phishing-and-email
  - credentials/password-attacks
references:
  - attack-t1087
  - rfc-5321
  - rfc-1939
  - rfc-9051
  - rfc-7208
  - rfc-7489
  - nvd-cve-2014-6271
  - nmap-nsedoc
---

## Overview

Mail servers accept messages on SMTP (25, and 587 for authenticated
submission) and deliver them to clients over POP3 (110, 995 with TLS) or IMAP
(143, 993 with TLS). Enumeration identifies the software, the commands and
authentication mechanisms each service accepts, and whether the server
reveals which user names exist. Exchange and other Windows mail servers also
leak the host and domain names through NTLM authentication.

## Purpose

- Identify server software and versions.
- Find user-name disclosure through `VRFY`, `EXPN` or `RCPT TO` responses.
- Check whether the server relays mail for outside senders (open relay).
- Confirm that credentials are only accepted over TLS.
- Read the domain's SPF and DMARC records to judge spoofing exposure; see
  [DNS enumeration](dns-enumeration.md).

## Technical explanation

### SMTP conversation

An SMTP client greets the server with `EHLO <name>`; the server answers with
its capabilities (`STARTTLS`, `AUTH PLAIN LOGIN NTLM`, `SIZE`, `VRFY`).
Three commands can reveal accounts:

| Command | Purpose | Disclosure |
|---|---|---|
| `VRFY <user>` | Verify a mailbox | `250`/`252` for existing users, `550` for unknown ones on misconfigured servers |
| `EXPN <list>` | Expand a mailing list | Lists the members |
| `RCPT TO:<user@domain>` | Name a recipient | Different replies for valid and invalid recipients when the server validates during the session |

A `252` reply ("cannot verify, but will accept") is the safe default; it
reveals nothing. Postfix answers `252` for existing local users and `550`
for unknown ones unless `disable_vrfy_command = yes` is set.

### Open relay

A relay accepts mail from any sender to any external recipient. It is a
serious finding because it lets anyone send mail that appears to come from
the organisation's infrastructure. Test it only with recipients you control.

### POP3 and IMAP

Both protocols authenticate users and then let them list and read mail.
POP3 commands are `USER`, `PASS`, `LIST`, `RETR <n>` and `QUIT`; IMAP uses
tagged commands such as `a1 LOGIN`, `a2 LIST "" "*"` and `a3 CAPABILITY`.
Credentials sent before `STARTTLS` or on the plain ports travel in clear
text. `CAPABILITY` responses list mechanisms such as `LOGINDISABLED`,
which shows that plain-text login is refused before TLS.

### NTLM information

When a mail service offers NTLM authentication, sending an NTLM negotiate
message returns a challenge that contains the server's NetBIOS name, DNS
name, domain and OS build, without credentials. The `*-ntlm-info` NSE
scripts read it.

### Historical: Shellshock through mail

CVE-2014-6271 (Shellshock) let attackers run commands through Bash
environment variables. Mail setups that passed message headers to Bash
scripts (for example procmail or custom Postfix filters) were exploitable by
sending mail. It is a research reference today: check Bash versions and
filter scripts rather than reproducing the exploit.

## Relevant tools

| Tool | Use |
|---|---|
| [Nmap](tool:nmap) | `smtp-commands`, `smtp-enum-users`, `smtp-ntlm-info`, `smtp-open-relay`, `pop3-capabilities`, `pop3-ntlm-info`, `imap-capabilities`, `imap-ntlm-info` |
| [netcat](tool:netcat) and [Telnet](tool:ftp-tftp-and-telnet-clients) | Manual SMTP, POP3 and IMAP sessions |
| [OpenSSL](tool:openssl) | Connect to TLS ports and test STARTTLS |
| [Swaks](tool:swaks) | Scripted SMTP tests, including relay checks |
| [smtp-user-enum](tool:smtp-user-enum) | Automated VRFY, EXPN and RCPT checks |

## Safe technical references

Capabilities, NTLM information and user-name disclosure with NSE:

```bash
nmap -p 25,587 --script smtp-commands,smtp-ntlm-info <target>
nmap -p 25 --script smtp-enum-users --script-args smtp-enum-users.methods={VRFY,RCPT} <target>
nmap -sV -p 110,143,993,995 --script pop3-capabilities,pop3-ntlm-info,imap-capabilities,imap-ntlm-info <target>
```

Manual SMTP session (type the commands after the banner):

```bash
nc -nv <target> 25
```

```text
EHLO test.example.com
VRFY <user>
QUIT
```

TLS ports and STARTTLS:

```bash
openssl s_client -connect <target>:993 -quiet
openssl s_client -connect <target>:25 -starttls smtp -crlf
```

Open-relay test with a recipient mailbox you control; `--quit-after RCPT`
stops before any message is sent:

```bash
swaks --to <test-mailbox> --from <outside-address> --server <target> --quit-after RCPT
nmap -p 25 --script smtp-open-relay <target>
```

Check capabilities from Python's standard library (IMAP over TLS on 993):

```python
import imaplib, sys
host = sys.argv[1]
with imaplib.IMAP4_SSL(host) as m:
    print(m.capabilities)
```

## Important parameters

| Parameter | Meaning |
|---|---|
| `smtp-enum-users.methods={VRFY,EXPN,RCPT}` | Which commands the NSE script tries |
| `-starttls smtp` / `imap` / `pop3` | Upgrade a plain connection to TLS |
| `-crlf` | Send CRLF line endings, which SMTP requires |
| `--quit-after RCPT` | Swaks stops after the recipient stage |
| `--from`, `--to`, `--server` | Swaks envelope sender, recipient and server |

## Common mistakes

- Reading `252` as "user exists". It means the server will not say.
- Testing relay with a real third-party address. Use a mailbox you control
  and stop after `RCPT`.
- Typing commands with bare LF line endings into `openssl s_client`; some
  servers ignore them until `-crlf` is set.
- Trying passwords against POP3 or IMAP without the lockout policy; mail
  logins often share the domain's lockout. See
  [Password attacks](../credentials/password-attacks.md).

## Detection opportunities

- Many `VRFY`, `EXPN` or rejected `RCPT TO` commands from one client in the
  mail log (Postfix `maillog`, Exchange protocol logs).
- Relay attempts: `Relay access denied` (Postfix) or 550 5.7.x rejections.
- Authentication failures on POP3 and IMAP (Dovecot logs `auth failed`);
  Exchange logs them as 4625 on the server.
- Clients that authenticate without TLS.

## Mitigation

- Disable `VRFY` and `EXPN` (`disable_vrfy_command = yes` in Postfix) and
  avoid recipient validation that differs for unknown users at the edge, or
  rate-limit it.
- Relay only for authenticated users and internal networks.
- Require TLS before authentication (`LOGINDISABLED` until `STARTTLS`; close
  110 and 143 where 995 and 993 suffice).
- Publish SPF, DKIM and a DMARC policy of `quarantine` or `reject`.
- Keep Bash and mail filter scripts patched; never pass headers to a shell.
