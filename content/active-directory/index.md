---
title: Active Directory
description: How an Active Directory domain's objects, trusts and Kerberos authentication create privilege-escalation paths — recon, BloodHound-driven path finding, and the order in which the pages in this section cover enumeration, specific abuse techniques, detection and mitigation.
class: sensitive
status: unverified
related:
  - windows-security/index
  - credentials/index
  - credentials/kerberos
  - credentials/ntlm
  - post-exploitation/index
  - tools/index
references:
  - ms-ad-trusts
  - bloodhound
  - repo-powerview
---

Active Directory centralises identity for a Windows network: one domain
controller (or several, replicated) holds every user, computer and group as
an object, and issues the Kerberos tickets and NTLM responses that prove who
is making a request. That centralisation is also what makes a single
misconfigured permission, an old trust, or one over-privileged service
account a path from a low-privileged domain account to Domain Admin — the
permission graph, not any one exploit, is usually the attack surface.

This section is organised the way an authorised assessment actually works:
**recon → map the graph → find a path → understand why it works → check for
it defensively.** Each page explains a mechanism, gives read-only commands
that show whether a host or domain is exposed, and describes the abuse
technique in prose rather than as a ready-to-run exploit chain — see the
[content policy](../content-policy.md#sensitive). Only attempt any of this
against a domain you are authorised to test, in an authorised engagement or
lab (OSCP AD set, CRTP, HTB, GOAD).

## Suggested order of checks

1. **Orient.** What a domain, forest and trust actually are, and the objects
   and attributes everything else refers to: [Fundamentals](fundamentals.md).
2. **Recon.** Unauthenticated and authenticated enumeration of users,
   groups, computers and shares: [Enumeration](enumeration.md), then
   [LDAP](ldap.md) for attribute-level queries.
3. **Map the graph.** Collect and read the attack-path graph:
   [BloodHound and PowerView](bloodhound-and-powerview.md).
4. **Find a path.** The specific mechanisms BloodHound's edges represent:
   [Kerberoasting and AS-REP roasting](roasting.md),
   [ACL abuse](acl-abuse.md),
   [Delegation and coercion](delegation-and-coercion.md),
   [Group Policy abuse](group-policy.md),
   [Credential access](credential-access.md),
   [Pass-the-hash and overpass-the-hash](pass-the-hash.md),
   [Managed accounts and LAPS](managed-accounts-and-laps.md),
   [Active Directory Certificate Services](adcs.md),
   [Domain controller vulnerabilities](dc-vulnerabilities.md).
5. **Move and persist.** Once a path lands: [Lateral movement](lateral-movement.md),
   [NetExec](netexec.md), [Domain persistence](domain-persistence.md).
6. **Cross a boundary.** When the domain is not the only one in scope:
   [Trusts](trusts.md).

## Pages in this section

| Page | Covers |
|---|---|
| [Fundamentals](fundamentals.md) | Domains, forests, trusts, the object model, SPNs and the built-in privileged groups |
| [Enumeration](enumeration.md) | Unauthenticated and credentialed recon of users, groups, computers and shares |
| [LDAP](ldap.md) | Direct LDAP queries and filters, corrected against the source notes |
| [BloodHound and PowerView](bloodhound-and-powerview.md) | Collecting and reading the attack-path graph |
| [Kerberoasting and AS-REP roasting](roasting.md) | Requesting and cracking service and AS-REP tickets |
| [ACL abuse](acl-abuse.md) | GenericAll, WriteDacl, ForceChangePassword and the other abusable permissions |
| [Delegation and coercion](delegation-and-coercion.md) | Unconstrained, constrained and resource-based constrained delegation, and coercing authentication |
| [Group Policy abuse](group-policy.md) | Reading and abusing Group Policy Objects and their permissions |
| [Credential access](credential-access.md) | DCSync, NTDS.dit extraction and LSASS access in a domain context |
| [Pass-the-hash and overpass-the-hash](pass-the-hash.md) | Reusing an NTLM hash or Kerberos key without the plaintext password |
| [Managed accounts and LAPS](managed-accounts-and-laps.md) | gMSA and LAPS password retrieval, and what their protections actually stop |
| [Active Directory Certificate Services](adcs.md) | The ESC1–ESC8 misconfiguration classes and certificate-based persistence |
| [Domain controller vulnerabilities](dc-vulnerabilities.md) | Zerologon and other DC-specific CVEs, patch and configuration checks |
| [Trusts](trusts.md) | Domain and forest trust direction, SID history and cross-trust abuse |
| [Lateral movement](lateral-movement.md) | Remote execution and ticket reuse once valid material is held |
| [NetExec](netexec.md) | What NetExec actually does across SMB, LDAP and WinRM, and how to read its output |
| [Domain persistence](domain-persistence.md) | Golden and silver tickets, AdminSDHolder, DCSync rights and Shadow Credentials as concepts |

## Sources

This section migrates the Active Directory material in OSCP notes chapters
11–14 and OSEP notes chapters 12–13, and the repository's earlier
`privilege-escalation/active-directory-privesc.md`. Corrections to the
source notes are stated on the page where the topic appears.
