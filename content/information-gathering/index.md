---
title: Information gathering
description: "Reconnaissance: passive OSINT, DNS, host discovery and port scanning, per-service and web enumeration, vulnerability analysis, and the external surface."
origin: information-gathering/information-gathering.md intro, Recon → next step
---

The phase before everything else. Map the attack surface, then let what you find
drive scanning → enumeration → exploitation.

> [!IMPORTANT]
> Authorized scope only — passive first, then active, and respect the Rules of
> Engagement on what you may touch.

> [!NOTE]
> Placeholders: `TARGET`, `TARGET_IP`, `DOMAIN` (example.com), `CIDR`
> (10.10.10.0/24), `ATTACKER_IP`.

## Recon → next step

- Open web port → [Web application enumeration](web-enumeration.md), then test the app.
- 445/139/389/88 open → it's AD: [Active Directory enumeration](../active-directory/enumeration.md).
- Got a shell → [Post-exploitation](../post-exploitation/index.md) + local privesc ([Linux](../linux-privilege-escalation/index.md), [Windows](../windows-privilege-escalation/index.md)).
- Internal subnet behind the host → [Tunneling and pivoting](../tunneling-and-pivoting/index.md).
