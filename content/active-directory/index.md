---
title: Active Directory
description: "Active Directory privilege escalation: recon, BloodHound, finding a path, abusing it, and escalating to Domain Admin."
origin: privilege-escalation/active-directory-privesc.md intro, §0
sources:
  - impacket
  - bloodhound
---

> [!IMPORTANT]
> Authorized engagements / labs (CRTP, OSCP AD, GOAD, HTB) only.

Flow: **recon → BloodHound → find a path → abuse it → escalate to Domain Admin / DA-equivalent.**

> [!NOTE]
> Placeholders: `DOMAIN` (corp.local), `DC_IP`, `USER`, `PASS`, `NTHASH`, `ATTACKER_IP`.

## Toolboxes

- **Impacket** (Linux): secretsdump, GetUserSPNs, GetNPUsers, psexec, wmiexec, smbexec, ntlmrelayx, getST, dcomexec, mssqlclient.
- **NetExec (nxc)** — successor to CrackMapExec.
- **BloodHound + SharpHound / bloodhound-python** — the map.
- **Rubeus, Certify, Mimikatz, PowerView, Whisker, Certipy** — Windows/AD abuse.
