---
title: Domain controller vulnerabilities
description: Why protocol-implementation flaws in Netlogon, LSA RPC and the print spooler have produced some of the highest-impact domain-controller CVEs, and the patch and configuration checks that confirm exposure.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md §14
related:
  - active-directory/delegation-and-coercion
  - active-directory/credential-access
  - windows-security/kernel-vulnerabilities
references:
  - attack-t1068
  - ms-kerberos
---

## Overview

A small number of protocol-implementation flaws in core domain-controller
services have had outsized impact because they bypass authentication
entirely or escalate an ordinary domain user straight to Domain Admin.
These are patch-and-configuration issues, not misconfigurations of
permissions — the fix is almost always "install the update and verify the
enforcement setting," and the correct way to document exposure is a
patch-level check, never a live exploitation attempt against a production
domain controller.

## Purpose

- Explain, by name and mechanism, why each of these well-known CVE classes
  works, without reproducing exploit code.
- Make clear that confirming exposure means checking patch level and
  configuration, not running the exploit.
- Flag why DC-targeting proof-of-concept tools in particular carry real
  risk of denial of service if run.

## Technical explanation

### Netlogon authentication bypass

The Netlogon Remote Protocol's original implementation used a
predictable initialization vector in its challenge-response cryptography,
which an attacker could exploit to authenticate as the domain controller
itself with no credentials, then reset its machine account password —
effectively locking the legitimate DC out of its own domain trust
relationship until remediated. Microsoft's patch enforces a cryptographically
secure challenge and, in its enforcement phase, rejects any client that
has not been updated to use secure RPC. **Testing for this must never be
done against a production domain controller with a tool that calls the
vulnerable function for real** — doing so can irreversibly change the DC's
machine account password and break domain trust, which is why exposure
should be confirmed by patch level and enforcement-mode registry state,
not by invoking the function.

### Kerberos PAC/SID validation bypass

A related family of flaws involves a domain controller's validation of
the Privilege Attribute Certificate (PAC) inside a Kerberos ticket — if
the DC does not correctly re-validate the SID history or object class
claims embedded in a service ticket, a low-privileged account can present
a crafted ticket that the DC accepts as belonging to a privileged
identity. Patches for this class tighten PAC validation and, in some
cases, add strict enforcement of SID filtering across trust boundaries
(see [Trusts](trusts.md)).

### Print spooler remote code execution

A flaw in the print spooler service's handling of remote driver
installation allowed a authenticated low-privileged user to install an
arbitrary driver with SYSTEM privileges on the target — devastating when
the target was a domain controller, since spooler is enabled there by
default on older builds. The fix set is both a patch and a configuration
change: disabling the spooler service on domain controllers (it has no
legitimate reason to run there) closes this regardless of patch level.

## Relevant tools

- [PetitPotam](tool:petitpotam) is referenced here only as the
  coercion-mechanism tool covered in
  [Delegation and coercion](delegation-and-coercion.md); it is not itself
  a DC-vulnerability exploit.
- Vendor and CERT advisories (linked below) are the authoritative source
  for each CVE's patch identifier and detection guidance; this page
  intentionally does not name or link proof-of-concept exploit tools for
  these specific CVEs.

## Safe technical references

Confirm Netlogon secure-RPC enforcement is active, rather than testing the
vulnerable call directly:

```powershell class=defensive
Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Services\Netlogon\Parameters' -Name FullSecureChannelProtection
```

Confirm the print spooler service is disabled on domain controllers,
which removes the print-spooler RCE exposure regardless of patch state:

```powershell class=defensive
Get-Service -Name Spooler -ComputerName (Get-ADDomainController).HostName
```

Check installed update level against a domain controller's current patch
baseline (a read-only inventory check, not an exploit attempt):

```powershell class=defensive
Get-HotFix -ComputerName (Get-ADDomainController).HostName | Sort-Object InstalledOn -Descending | Select-Object -First 20
```

## Important parameters

| Item | Meaning |
|---|---|
| `FullSecureChannelProtection` | Registry value confirming Netlogon enforcement mode is active |
| Spooler service state | Should be disabled on every domain controller |
| PAC validation / SID filtering | Trust-boundary setting that blocks cross-domain privilege-claim forgery |

## Common mistakes

- Running a public proof-of-concept exploit against a production domain
  controller "just to check" — several of these (Netlogon in particular)
  can break the DC's trust relationship as a side effect of a successful
  check, not just of a successful attack.
- Assuming a patched DC is safe without separately confirming the
  enforcement-mode configuration, which some of these patches require to
  be enabled explicitly.
- Leaving the print spooler enabled on domain controllers out of habit,
  when it serves no legitimate purpose there.

## Detection opportunities

- Event log entries for Netlogon secure-channel failures (event 5827/5828
  once enforcement mode is active) indicate clients that would have been
  vulnerable or are misconfigured.
- Unexpected machine account password changes for a domain controller
  object are a strong indicator of attempted or successful Netlogon abuse.
- Driver-installation events on a domain controller, or spooler service
  activity where it should be disabled, indicate print-spooler-based
  exploitation attempts.

The relevant general ATT&CK technique is Exploitation for Privilege
Escalation (T1068); consult the vendor advisory for each specific CVE for
its own detection guidance.

## Mitigation

- Apply vendor security updates to domain controllers on a defined,
  tested schedule, prioritizing any update tied to a domain-controller-
  specific advisory.
- Enable Netlogon secure-RPC enforcement mode after confirming no
  legacy, unpatched systems depend on the vulnerable fallback.
- Disable the print spooler service on all domain controllers.
- Enforce SID filtering and PAC validation across every trust boundary
  (see [Trusts](trusts.md)).
