---
title: Phishing and e-mail delivery
description: How authorized phishing assessments deliver messages — Swaks and sendEmail options, priority headers used as pressure cues, callback and reconnaissance documents — and how SPF, DKIM, DMARC, attachment filtering and mail-gateway logs detect and stop them.
class: sensitive
status: unverified
related:
  - initial-access/index
  - initial-access/malicious-documents
  - initial-access/script-and-shortcut-files
  - information-gathering/mail-services
  - information-gathering/passive-osint
references:
  - attack-t1566
  - attack-t1566-001
  - attack-t1566-002
  - attack-t1204-002
  - rfc-7208
  - rfc-6376
  - rfc-7489
  - ms-internet-macros
  - ms-asr-rules
  - nist-800-115
  - eicar
---

## Overview

Phishing is the delivery of a message that persuades a person to open a file,
follow a link or hand over credentials. In an assessment it tests mail
filtering, endpoint controls and user reporting together. The source notes
cover sending messages from the command line with Swaks and sendEmail, adding
headers that make a message look urgent, and sending small "callback"
documents before the real payload.

## Purpose

- Know what a phishing test needs to be authorized and safe.
- Understand the sending tools and the headers they set.
- Verify mail defenses (sender authentication, attachment filtering) with
  harmless tests.
- Know what delivery leaves in mail and endpoint logs.

## Technical explanation

### Authorized phishing assessments

A phishing test involves real people, so it needs more than technical scope:
written approval naming the target addresses, an agreed pretext, rules for
handling any credentials or data received, a stop condition, and a contact
who can halt the campaign. Sending to anyone outside the agreed list is
unauthorized. Sending infrastructure should be dedicated to the test and torn
down afterwards.

### Sending messages from the command line

Swaks (Swiss Army Knife for SMTP) and sendEmail send a message through a
chosen SMTP server, with optional authentication and attachments. The source
compares four variants:

| Variant | SMTP authentication | Custom headers | Notes |
|---|---|---|---|
| Swaks, plain | No | Subject only | Open relay or internal server that accepts the sender |
| Swaks with authentication | Yes (`--auth LOGIN`) | Subject only | Server that requires a mailbox login, as most do |
| Swaks with priority headers | No | `X-Priority`, `Importance` | Adds urgency cues |
| sendEmail | No | Subject only | Simpler syntax, unmaintained upstream |

The source's Swaks commands also add `--suppress-data`, which only shortens
Swaks's own screen output.

### Headers as pressure cues

`X-Priority: 1 (Highest)` and `Importance: High` make clients show a
high-priority marker. They change nothing about delivery, but they are a
classic social-engineering cue (urgency) and a useful signal for mail filters
when combined with an external sender and an attachment.

### Sender authentication

Whether a forged sender address reaches the inbox depends on the recipient
domain's checks:

| Mechanism | What it checks |
|---|---|
| SPF ([RFC 7208](https://www.rfc-editor.org/rfc/rfc7208)) | Whether the sending server's IP is authorised for the envelope sender's domain |
| DKIM ([RFC 6376](https://www.rfc-editor.org/rfc/rfc6376)) | A signature over headers and body, made with the sending domain's key |
| DMARC ([RFC 7489](https://www.rfc-editor.org/rfc/rfc7489)) | That SPF or DKIM passes for the domain in the visible `From:` header, and what to do if not (`p=none`, `quarantine`, `reject`) |

A domain without a DMARC `reject` policy can often be spoofed towards
receivers that honour the record; look-alike domains avoid the check
entirely, which is why they are common in real campaigns.

### Callback and reconnaissance documents

The OSEP notes send harmless macros before any payload. One only makes the
target contact the tester's server when opened (a "callback ping"); others
report whether Office is 32-bit or 64-bit through `curl` or PowerShell, so that
later stages match the process they will run in. The architecture macro infers
this from the path of `winword.exe` in `Win32_Process` (no
`Program Files (x86)` means 64-bit). That guess is wrong for 32-bit Office on
32-bit Windows, which installs under `Program Files`. Both confirm that macros run and that outbound HTTP
is allowed. To defenders the pattern looks the same as a real attack: an
Office process starting a command interpreter or making a web request right
after a document opens.

### Delivery chain in the source

The source's examples follow one chain: build a document or file
([Malicious documents](malicious-documents.md),
[Script and shortcut files](script-and-shortcut-files.md)), host the next stage
on a web or WebDAV server, start a listener, send the message with the file
attached, and wait for the user to open it. Each link is a detection and
prevention point.

## Relevant tools

| Tool | Use here |
|---|---|
| [Swaks](tool:swaks) | SMTP test transactions and message sending |
| [sendEmail](tool:sendemail) | Alternative sender used in the source |
| [dig](tool:dig) | Read SPF and DMARC records |
| [oletools](tool:oletools) | Analyse attachments that come back from a test or a real campaign |

## Safe technical references

Read a domain's SPF and DMARC policies:

```bash class=assessment
dig +short TXT <domain> | grep -i 'v=spf1'
```

```bash class=assessment
dig +short TXT _dmarc.<domain>
```

Check whether a mail server accepts a recipient, without sending a message:

```bash class=administration
swaks --to <test-mailbox> --server <mail-server> --quit-after RCPT
```

Verify that the mail gateway blocks malware by sending the industry-standard
EICAR test file (harmless by design) to a mailbox you own. `<eicar-file>` is
the test file from the EICAR website:

```bash class=defensive
swaks --to <test-mailbox> --server <mail-server> --header "Subject: Gateway AV test" --attach @<eicar-file> --suppress-data
```

## Important parameters

| Option | Tool | Meaning |
|---|---|---|
| `-t`, `--to <address>` | Swaks | Recipient |
| `-f`, `--from <address>` | Swaks | Envelope sender (also used for the `From:` header unless overridden) |
| `-s`, `--server <host[:port]>` | Swaks | Server to connect to; without it Swaks looks up the recipient domain's MX |
| `--attach @<file>` | Swaks | Attach a file; `@` marks a file name |
| `--body @<file>` or `--body '<text>'` | Swaks | Message body |
| `--header '<Name: value>'` | Swaks | Add or replace a header |
| `--auth [<type>]`, `--auth-user`, `--auth-password` | Swaks | SMTP authentication; omit the password to be prompted |
| `-n`, `--suppress-data` | Swaks | Summarise the DATA part of the transcript |
| `-f`, `-t`, `-s`, `-u`, `-m`, `-a` | sendEmail | From, to, server[:port], subject, message, attachment |

## Common mistakes

- Using bare file names with Swaks `--body` and `--attach`, as the source does.
  Current Swaks reads a file only when the name is prefixed with `@`; reading a
  bare file name is deprecated, and a name that does not exist is sent as
  literal text.
- Putting the SMTP password on the command line, where it lands in shell
  history and process listings. Let Swaks prompt for it.
- Sending from infrastructure shared with other clients or work; the domain's
  reputation and the client's data mix.
- Treating a delivered message as a successful test. The measures that matter
  are who opened it, who reported it, and whether endpoint controls stopped
  the next stage.

## Detection opportunities

- Mail gateway logs: SPF, DKIM and DMARC failures; first-time senders;
  newly registered or look-alike domains; high-priority headers on external
  mail with attachments.
- Attachment types that are rarely legitimate by mail: macro-enabled Office
  files, `.hta`, `.js`, `.vbs`, `.lnk`, `.library-ms`, `.iso`.
- Endpoint: Office, Outlook or a browser starting `cmd.exe`, `powershell.exe`,
  `wscript.exe`, `cscript.exe` or `mshta.exe` (Sysmon event 1, Windows 4688).
- User reports through a "report phishing" button.

## Mitigation

- Publish SPF, DKIM and a DMARC policy that ends at `p=reject` for all sending
  domains, including ones that never send mail.
- Block or quarantine high-risk attachment types at the gateway.
- Keep Office's default block on macros in files from the internet, and
  enable attack surface reduction rules for Office and script child processes.
- Tag external mail and give users a one-click reporting button.
- Use phishing-resistant multi-factor authentication so stolen passwords are
  not enough.
