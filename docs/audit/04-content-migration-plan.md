# Content migration plan

## Inputs

| Input | Pages / files | Notes |
|---|---:|---|
| `content/` at `7ff3ffe` | 57 pages, 137 code blocks, 862 code lines | Migrated from six legacy files at `42dec82`; every page *Unverified*; 11 *Needs review* notes. |
| *OSCP Notes by Jyothendra* (PDF) | 323 pages | Personal PEN-200/OSCP study notes. Numbered headings (20 chapters, 626 headings), 1,314 code elements, 24 tables, 36 images, 191 unique links. |
| *OSEP Notes by Jyothendra* (PDF) | 223 pages | Personal PEN-300/OSEP study notes. Unnumbered headings (221), 444 code elements, 5 tables, 19 images, 33 unique links. Roughly half of the pages are payload, injection and evasion code. |

Both PDFs were printed from HTML by Headless Chrome and are **tagged**: the
structure tree holds the real heading levels, code blocks, tables and figures.
Text was rebuilt in reading order from that tree; 0.44 % of the OSCP glyphs
(1,991 of 450,286, mostly chapter titles beginning with an emoji) carry no
marked-content id and were recovered from their position on the page. Details
and the full section list are in [`docs/PDF-INVENTORY.md`](../PDF-INVENTORY.md).

## Principles

1. **Original explanations.** Notes are rewritten in our own words. Command
   syntax is a fact and is kept where the policy allows; prose, screenshots and
   tables are not copied verbatim.
2. **Attribution.** Both PDFs are credited to their author on every page built
   from them and on the *Sources and credits* page. OffSec course material and
   branding (the cover banner, logos) are not reproduced.
3. **Classification first** (Phase 4). Every page carries one of six classes;
   every code block carries a class or inherits a safe one from its page.
4. **Assessment yes, exploitation no.** Commands that *find* a weakness
   (read-only enumeration, configuration review, log queries) stay as
   commands. Steps that *use* a weakness — credential theft, payload
   delivery, phishing, reverse shells, persistence, security-control bypass,
   destructive exploits — become an explanation of the mechanism, the
   evidence it leaves, and how to prevent it. The build rejects code blocks
   classed as sensitive.
5. **No silent loss.** Every PDF heading maps to a destination page and anchor,
   or to a documented exclusion with a reason. Every legacy code line or
   sentence that leaves `content/` is listed with a reason in the
   preservation exceptions. Both are enforced by tests.
6. **Lab data stays out.** Lab IP addresses, hostnames, user names, passwords,
   hashes and flags are replaced by placeholders or dropped.

## Classification

| Class | Key | Commands shown? | Copy button? |
|---|---|---|---|
| 1. General system administration | `administration` | Yes | Yes |
| 2. Defensive security | `defensive` | Yes | Yes |
| 3. Read-only security assessment | `assessment` | Yes | Yes |
| 4. Authorized lab concept | `lab-concept` | Tool usage as documented by its authors, for lab networks (tunnelling) | No |
| 5. Sensitive dual-use technique | `sensitive` | No: concept, detection, mitigation, vendor references | No |
| 6. Historical or research reference | `research` | No | No |

A page's class is the most sensitive class of anything it documents, so the
badge never understates a page.

## Target information architecture

Folders are categories; ★ marks pages that are new.

| Category | Pages |
|---|---|
| Start here | Getting started · Methodology ★ · Reporting ★ |
| Information gathering | Overview · Passive OSINT · DNS · Network discovery and port scanning · Service enumeration · Remote access services ★ · Windows network services ★ · Directory services ★ · Mail services ★ · Infrastructure services ★ · Database services ★ · Web application enumeration · Content discovery ★ · Vulnerability analysis · External attack surface |
| Web application security ★ | Overview · XSS · File inclusion · File upload · SQL injection · XXE · Access control and IDOR · Command injection · Vulnerable components · Web shells |
| Client-side attacks and initial access ★ | Overview · Phishing and email security · Office macros · Windows library files · Script hosts |
| Payloads and defense evasion ★ | Overview · Antivirus and EDR · Payload types · In-memory execution · Process injection · Obfuscation and encryption |
| Credentials and authentication ★ | Overview · NTLM · Kerberos · Password attacks · Password cracking and hash formats · Credential storage · LSASS and Mimikatz · Default credentials · Authentication monitoring |
| Linux security ★ | Overview · Enumeration · Users and passwords · Filesystem permissions · SUID and capabilities · Sudo · Scheduled tasks · Services · Shared libraries · Kernel vulnerabilities · Containers · SSH security · DevOps tooling · Kerberos on Linux · Assessment tools |
| Windows security ★ | Overview · Architecture · Enumeration · Privileges and tokens · Services · Scheduled tasks and registry · Credential exposure · User Account Control · Application control · PowerShell security · Defender and LSA protection · Firewall and remote access · Kernel vulnerabilities · Assessment tools |
| Privilege escalation ★ | Overview · Linux checklist · Windows checklist · Permission analysis · Detection and remediation |
| Active Directory | Overview · Enumeration · LDAP ★ · BloodHound ★ · Roasting · Group Policy ★ · Managed accounts and LAPS ★ · ACL abuse · Delegation and coercion · Credential access · Pass-the-hash · Domain persistence · AD CS · DC vulnerabilities · Trusts · NetExec ★ · Security assessment ★ |
| Database security ★ | Overview · MSSQL architecture · MSSQL enumeration · MSSQL permissions · Linked servers · Code execution surfaces · MySQL and PostgreSQL · Assessment tools |
| Tunneling and pivoting | Overview · SSH · Relays and SOCKS · Windows · ligolo-ng · chisel · Metasploit routing · Restricted egress · Detection and segmentation ★ |
| Post-exploitation | Overview · Shells · File transfer · Situational awareness · Credential looting · Lateral movement · Persistence · Evidence and cleanup · Utilities ★ |
| Security tools ★ | Generated from `content/_tools.json`: an index with filters plus one page per tool category |
| About | Contributing · Content policy ★ · Sources and credits ★ |

### Moved pages

The two privilege-escalation folders become *Linux security* and *Windows
security*; their old URLs get redirect pages so published links keep working.

| Old | New |
|---|---|
| `linux-privilege-escalation/index` | `privilege-escalation/linux-checklist` |
| `linux-privilege-escalation/{enumeration,sudo,suid-and-capabilities,containers}` | same name under `linux-security/` |
| `linux-privilege-escalation/cron-services-path` | `linux-security/scheduled-tasks` |
| `linux-privilege-escalation/weak-permissions` | `linux-security/filesystem-permissions` |
| `linux-privilege-escalation/kernel-exploits` | `linux-security/kernel-vulnerabilities` |
| `linux-privilege-escalation/credential-hunting` | `linux-security/users-and-passwords` |
| `linux-privilege-escalation/shell-stabilization` | `post-exploitation/shells` |
| `windows-privilege-escalation/index` | `privilege-escalation/windows-checklist` |
| `windows-privilege-escalation/enumeration` | `windows-security/enumeration` |
| `windows-privilege-escalation/token-privileges` | `windows-security/privileges-and-tokens` |
| `windows-privilege-escalation/{services,dll-hijacking}` | `windows-security/services` |
| `windows-privilege-escalation/registry-and-tasks` | `windows-security/scheduled-tasks-and-registry` |
| `windows-privilege-escalation/credential-hunting` | `windows-security/credential-exposure` |
| `windows-privilege-escalation/uac-bypass` | `windows-security/user-account-control` |
| `windows-privilege-escalation/kernel-exploits` | `windows-security/kernel-vulnerabilities` |
| `windows-privilege-escalation/shells` | `post-exploitation/shells` |

## Page structure

Topic pages use the same sections in the same order, checked by the build:
Overview · Purpose · Technical explanation · Relevant tools · Safe technical
references · Important parameters · Common mistakes · Detection opportunities ·
Mitigation. *References* and *Related topics* are rendered from front matter.
Category overviews and guides (Getting started, Methodology, Reporting,
About pages) use a lighter structure.

## Traceability

- `sources/oscp-notes.json` and `sources/osep-notes.json`: every heading with
  its number, level, title and page range, generated from the PDFs by
  `tools/pdf_inventory.py`.
- `sources/traceability.json`: destination (`page#anchor`), treatment
  (`migrated`, `concept`, `merged`, `excluded`) and, for exclusions, a reason.
  A section without its own entry inherits its parent's, so every section
  resolves.
- Tests check that every section resolves, every destination page and anchor
  exists, and every exclusion has a reason.
- The PDFs are **not committed**: the repository and its site are public,
  and the OSEP notes contain working payload code that the policy keeps off
  the site. Their SHA-256 hashes are recorded so a reviewer can confirm they
  hold the same files.

## Order of work

1. Generator: classification, block classes, structure check, references,
   provenance, tool data, redirects.
2. Inventory tool, manifests, traceability skeleton.
3. Content, category by category, updating traceability and preservation
   exceptions as each category is finished.
4. Front end, security hardening, tests, reports.
