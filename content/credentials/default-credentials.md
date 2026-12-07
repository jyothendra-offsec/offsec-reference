---
title: Default credentials
description: Why vendor default and guessable credentials remain a common way in, how to look up a product's defaults with the DefaultCreds-cheat-sheet client, the guessing strategy in the source notes, and how to find and remove defaults in your own estate.
class: assessment
status: unverified
related:
  - credentials/index
  - credentials/password-attacks
  - information-gathering/web-enumeration
  - information-gathering/other-services
references:
  - attack-t1078-001
  - cwe-1392
  - cwe-798
  - defaultcreds-cheat-sheet
  - cisa-sbd-default-passwords
  - nist-800-63b
---

## Overview

Many products ship with a known administrator account and password, and
many administrators reuse simple patterns such as a password equal to the
user name. Testing a handful of these combinations against a login page or
service is often the quickest finding of an assessment, and one of the most
damaging: a default administrator login on an application server, printer,
camera or management interface usually means full control of it. The source
notes cover a searchable database of vendor defaults, common combinations
and a short guessing strategy.

## Purpose

- Find a product's documented default accounts before an authorized test.
- Know which guessable combinations are worth trying, and how few attempts
  that should take.
- Inventory and remove default credentials in your own environment.

## Technical explanation

### Default credential databases

The notes rely on DefaultCreds-cheat-sheet, a community-maintained list of
vendor defaults with a command-line client, `creds`. A search prints product,
user name and password; `export` also writes the user names and passwords to
two files under `/tmp`, ready for a guessing tool; `update` refreshes the
records; `--proxy` sends the client's own requests through a proxy. The
client only queries its own database and never contacts the target. The
notes add that the list is not complete: vendor manuals, installation guides
and support forums remain the primary source.

### Common combinations

The notes list the combinations they try first. In general form:

| Pattern | Example shape | Why it works |
|---|---|---|
| Vendor default | `admin` / `admin`, `root` / `root`, product-specific accounts | Never changed after installation |
| Password equals user name | `<user>` / `<user>` | Set quickly by an administrator or by a setup script |
| Product or host name | `<hostname>` / `<hostname>` | Chosen to be memorable on a single-purpose system |
| E-mail-style admin login | `admin@<domain>` / `admin` | Web applications that use an e-mail address as the login |
| User names found during enumeration | `<user>` / `<user>` | Names harvested from document metadata, web pages or directory listings |
| Weak administrator password | `admin` / `password`, `admin` / `1234`, `admin` / `admin123` | Set during setup and never replaced |
| Role account named after its job | `guest`, `test`, `user`, `support`, `manager`, `operator`, `service`, each with the same password | Shared or test accounts created for convenience |
| Database service account | `postgres` / `postgres`, `mysql` / `mysql` | Set by an administrator or an installation script |

Two of the notes' comments are wrong about the products. Windows has no
default password for `Administrator`: one is set during setup, or the account
is disabled. PostgreSQL ships without a password for `postgres` (local `peer`
authentication), and MySQL's initial account is `root`, not `mysql`. So
`postgres` / `postgres` and `mysql` / `mysql` are common choices made by
administrators, not vendor defaults.

The notes' own examples include user names found in lab files with
`exiftool`; those lab values are not reproduced here.

### Guessing strategy

The notes' order of work:

1. Try documented vendor defaults for the exact product and version.
2. Try combinations specific to the target: its host name, product name and
   any user names already found.
3. Read metadata of downloaded documents and images for user names.
4. Only then move to wordlist-based guessing, within the limits described
   on [Online password attacks](password-attacks.md).

Steps 1 and 2 involve a few attempts per account, well under any sensible
lockout threshold. Default-credential checks still count as login attempts
and must be in the rules of engagement.

### Where defaults hide

Defaults are most common outside the core server estate: application server
manager consoles (Tomcat, JBoss, WebLogic), database administrator accounts
on development systems, network devices and their SNMP communities,
printers, IP cameras, baseboard management controllers (iDRAC, iLO, IPMI),
building management and operational technology. Products that generate a
unique password per device, or force a change at first login, remove the
problem at the source, which is what CISA asks manufacturers to do.

## Relevant tools

| Tool | Use here |
|---|---|
| [DefaultCreds-cheat-sheet](tool:defaultcreds-cheat-sheet) | Look up vendor default accounts |
| [SecLists](tool:seclists) | Includes default-credential lists by product |
| [ExifTool](tool:exiftool) | Reads author and user names from document metadata |
| [THC Hydra](tool:thc-hydra) | Tests a short list of pairs with `-C <file>` (see Online password attacks) |

## Safe technical references

Install the client and look up a product's defaults. Nothing is sent to the
target:

```bash class=administration
pip3 install defaultcreds-cheat-sheet
```

```bash class=assessment
creds search <product>
```

Refresh the local records:

```bash class=administration
creds update
```

Read the author fields of a document collected during an authorized test, a
common source of user names:

```bash class=assessment
exiftool -Author -Creator -LastModifiedBy <file>
```

On your own Apache Tomcat servers, list the accounts defined for the manager
applications; any account from the vendor examples must go:

```bash class=administration
grep -E '<user ' <tomcat-dir>/conf/tomcat-users.xml
```

## Important parameters

| Command or option | Meaning |
|---|---|
| `creds search <term>` | Search by product or vendor name |
| `creds search <term> export` | Also write `/tmp/<term>-usernames.txt` and `/tmp/<term>-passwords.txt` |
| `creds update` | Download new records |
| `--proxy=<url>` | Route the client's requests through a proxy (version 0.5.2 and later) |

## Common mistakes

- Stopping at the cheat sheet. Check the vendor's documentation for the exact
  version; defaults change between releases.
- Trying a long list of pairs against an account with a lockout policy. A
  default-credential check should take a handful of attempts.
- Forgetting non-web services that have their own accounts: databases,
  SNMP, IPMI, management agents.
- Reporting "default credentials" without naming the account, the product and
  where the default is documented, which the client needs to fix it.

## Detection opportunities

- Successful logins to vendor default account names (`admin`, `root`,
  `tomcat`, `sa`, `cisco`), especially from addresses that do not normally
  manage the device.
- A source trying the same short list of pairs across many devices or
  applications.
- Configuration audits and vulnerability scanners that flag known default
  credentials (run them on your own estate).

## Mitigation

- Change or disable every default account during deployment, and make it a
  checklist item in build and change procedures.
- Prefer products that set a unique password per device or force a change at
  first login (CISA Secure by Design).
- Keep an asset inventory that includes appliances, management controllers
  and OT devices, and audit it for defaults regularly.
- Put management interfaces on a dedicated network that ordinary users and
  the internet cannot reach.
- Block passwords that equal the user name or the product name (NIST SP
  800-63B context-specific words).
