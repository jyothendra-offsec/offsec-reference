---
title: Vulnerable and outdated components
description: Working from version numbers to known CVEs — Log4Shell (CVE-2021-44228) explained with detection and mitigation, the specific CVEs listed in the source notes with corrections, finding affected software on disk, and prioritising patches with the CISA KEV catalog.
class: sensitive
status: unverified
related:
  - web-security/index
  - information-gathering/vulnerability-scanning
  - information-gathering/web-enumeration
  - web-security/file-inclusion
  - web-security/sql-injection
  - web-security/cross-site-scripting
references:
  - cwe-1104
  - owasp-cs-vuln-deps
  - owasp-top-ten
  - nvd-cve-2021-44228
  - nvd-cve-2021-45046
  - nvd-cve-2021-45105
  - nvd-cve-2021-44832
  - apache-log4j-security
  - cisa-log4j
  - cwe-917
  - cwe-502
  - nvd-cve-2014-6287
  - nvd-cve-2015-6518
  - nvd-cve-2009-4623
  - nvd-cve-2018-18619
  - nvd-cve-2022-25486
  - cisa-kev
  - nvd
  - attack-t1190
  - owasp-crs
  - owasp-dependency-check
---

## Overview

Many web compromises use published vulnerabilities in software the
organisation did not write: frameworks, libraries, CMS plugins and small
appliances. The work is to identify exact versions, match them to advisories,
confirm whether the vulnerable code path is reachable, and patch. This page
covers the approach, Log4Shell as a detailed example, and the CVEs listed in
the source notes.

## Purpose

- Turn version information from enumeration into a list of confirmed
  vulnerabilities.
- Understand Log4Shell well enough to detect and remediate it.
- Keep the source's CVE list, with its errors corrected.

## Technical explanation

### From version to vulnerability

1. Record the exact product and version from banners, file headers, `readme`
   files or package manifests ([Web application enumeration](../information-gathering/web-enumeration.md)).
2. Look up advisories in the vendor's security pages and the
   [NVD](https://nvd.nist.gov/); check whether the CVE is in the
   [CISA KEV catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog).
3. Search local archives such as SearchSploit to learn whether public
   exploit code exists. A title match is not proof: check version ranges,
   required configuration and preconditions.
4. Confirm with the least intrusive check available, ideally a version check
   or vendor-provided detection, and report.

### Log4Shell (CVE-2021-44228)

Apache Log4j 2 supports *lookups*: expressions in the form `${prefix:name}`
that are replaced when a message is logged. The JNDI lookup made Log4j
resolve names through the Java Naming and Directory Interface, which can query
LDAP or RMI servers. Any application that logged attacker-controlled text,
such as a user agent, a search term or a login name, would therefore contact a
server named in that text. A malicious directory server could answer with a
reference that made the Java runtime load and run remote code.

The source notes describe the chain in three parts: the lookup string is only
a trigger; the attacker-controlled LDAP or RMI service supplies the next stage;
a listener receives the resulting shell. They place the string in a query
parameter and in HTTP headers, since anything logged is a candidate.

| Item | Detail |
|---|---|
| Affected | Log4j 2.0-beta9 through 2.15.0, excluding 2.12.2, 2.12.3 and 2.3.1 (per NVD) |
| Follow-up CVEs | CVE-2021-45046 (incomplete fix in 2.15.0), CVE-2021-45105 (denial of service), CVE-2021-44832 (JDBC Appender) |
| Fixed releases | 2.17.1 or later on Java 8; 2.12.4 on Java 7; 2.3.2 on Java 6 |
| Weakness | CWE-917 (expression language injection), CWE-502 (deserialization) |
| Not affected | Log4j 1.x is not affected by this CVE, but it is end of life with its own vulnerabilities |

### CVEs listed in the source

The source lists these entries with Exploit-DB references. NVD was checked for
each; corrections are noted.

| CVE | Product and flaw | Exploit-DB ID in source | Notes |
|---|---|---|---|
| CVE-2014-6287 | Rejetto HTTP File Server 2.3x before 2.3c: remote command execution through the search macro parser | 49584 | Matches NVD |
| CVE-2015-6518 | phpLiteAdmin: the source pairs it with "phpLiteAdmin ≤ 1.9.3 remote PHP code injection" | 24044 | **Mismatch**: NVD describes CVE-2015-6518 as cross-site scripting in phpLiteAdmin 1.1. No CVE for the 1.9.3 code-injection entry was confirmed |
| Unknown in source | Cuppa CMS `alerts/alertConfigField.php` local and remote file inclusion | 25971 | The 2013 Exploit-DB entry has no CVE. CVE-2022-25486 later describes file inclusion in the same script of CuppaCMS 1.0; whether it is the same flaw is unconfirmed |
| CVE-2009-4623 | Advanced Comment System 1.0: remote file inclusion through the `ACS_path` parameter | 9623 | NVD notes it may only apply when the installer's instructions were not followed. The source also links a GitHub proof of concept |
| CVE-2018-18619 | Advanced Comment System 1.0: SQL injection in `admin.php` | 45853 | The product is discontinued; remove it |

## Relevant tools

| Tool | Use here |
|---|---|
| [SearchSploit](tool:searchsploit) | Offline search of the Exploit Database archive |
| [Nmap](tool:nmap) | Version detection (`-sV`) feeding SearchSploit |
| [Nessus](tool:nessus) | Authenticated vulnerability scanning |
| [WPScan](tool:wpscan) | WordPress core, plugin and theme versions |
| [ysoserial](tool:ysoserial) | Java deserialization payloads; the source mentions it for Log4Shell (listed without usage) |
| [Netcat](tool:netcat) | Listener in the source's chain (see [Shells](../post-exploitation/shells.md)) |

## Safe technical references

Search the local Exploit Database archive for a product and version, printing
web links instead of local paths:

```bash class=assessment
searchsploit -w <product> <version>
```

Feed Nmap version detection results to SearchSploit:

```bash class=assessment
searchsploit --nmap scans/<host>-svc.xml
```

Find Log4j core JAR files on a Linux host. Applications that bundle Log4j
inside another JAR ("fat" or shaded JARs) are not found this way; use a
software-composition or SBOM scanner for those:

```bash class=defensive
sudo find / -xdev -type f -name 'log4j-core-*.jar' 2>/dev/null
```

Search logs, including rotated compressed logs, for lookup strings and common
obfuscated forms:

```bash class=defensive
zgrep -iE '\$\{(jndi|lower|upper|env|sys|::-)' <log-file>
```

Apache's documented stop-gap for versions that cannot be upgraded at once
removes the JNDI lookup class from the JAR. Upgrade as soon as possible; this
does not address the other Log4j CVEs:

```bash class=defensive
zip -q -d log4j-core-*.jar org/apache/logging/log4j/core/lookup/JndiLookup.class
```

## Important parameters

| Option or field | Meaning |
|---|---|
| `searchsploit -w` | Show Exploit-DB URLs rather than local paths |
| `searchsploit --nmap <file.xml>` | Match every service version in an Nmap XML file |
| CVSS score vs. KEV listing | Severity is not likelihood; KEV entries are known to be exploited and come first |
| Affected range | Read the exact boundaries and excluded releases, as in the Log4j table above |

## Common mistakes

- Reporting a CVE from a banner alone. Backported patches (common in Linux
  distributions) keep old version strings.
- Trusting CVE numbers copied between notes. Two of the five source entries
  above are wrong or unresolved.
- Treating `log4j-core` file names as a complete inventory; bundled copies
  are missed.
- The source describes ysoserial as a Windows tool. It generates Java payloads
  and runs wherever Java runs; ysoserial.net is the separate .NET project.
- Running public exploit code without reading it. Archived exploits can be
  destructive or contain errors.

## Detection opportunities

- Lookup strings (`${jndi:` and obfuscated variants) in web, application and
  WAF logs; OWASP CRS rule group 944 (Java) includes Log4Shell rules.
- Outbound LDAP (389, 636, 1389), RMI (1099) and DNS lookups to unusual
  domains from application servers.
- Java processes spawning shells.
- Unexpected requests to known vulnerable paths, for example HFS search
  requests or `alertConfigField.php`.

## Mitigation

- Keep an inventory (SBOM) of libraries and products, including transitive
  dependencies, and scan it continuously.
- Patch by priority: KEV-listed and internet-facing first.
- Remove discontinued software (Advanced Comment System, old phpLiteAdmin
  versions).
- Restrict outbound traffic from servers so callbacks fail.
- Keep WAF rules current as a temporary layer while patching.
