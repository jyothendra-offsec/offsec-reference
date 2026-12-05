---
title: Known DC vulnerabilities
description: ZeroLogon and other known domain controller CVEs.
status: unverified
origin: privilege-escalation/active-directory-privesc.md §13
related:
  - windows-privilege-escalation/kernel-exploits
  - active-directory/delegation-and-coercion
---

> [!CAUTION]
> Destructive — test carefully.

```bash
# CVE-2020-1472 ZeroLogon — can break the DC machine account; restore after.
python3 zerologon_tester.py DC_NETBIOS DC_IP
# noPac (CVE-2021-42278/42287), PetitPotam (MS-EFSR) coercion, PrintNightmare (CVE-2021-34527).
```
