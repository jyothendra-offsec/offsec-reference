---
title: Information gathering
description: Reconnaissance from passive sources to per-service enumeration — map the attack surface, then let what you find drive scanning, enumeration and testing.
class: assessment
origin: information-gathering/information-gathering.md
---

The phase before everything else. Map the attack surface, then let what you find
drive scanning → enumeration → exploitation.

> [!IMPORTANT]
> Authorized scope only — passive first, then active, and respect the Rules of
> Engagement on what you may touch.

## How the pages fit together

1. [Passive OSINT](passive-osint.md) and [External attack surface](external-surface.md)
   build the target list without touching internal systems.
2. [DNS enumeration](dns-enumeration.md) turns names into addresses and finds
   name-server misconfigurations.
3. [Network scanning](network-scanning.md) finds live hosts and open ports.
4. Each open service is enumerated on its own page (below).
5. [Vulnerability scanning](vulnerability-scanning.md) matches what you found to
   known weaknesses, to be confirmed by hand.

## Service enumeration

| Port | Service | Page |
|---|---|---|
| 21, 22, 23, 69/UDP, 3389, 5900, 5985/5986 | FTP, SSH, Telnet, TFTP, RDP, VNC, WinRM | [Remote access services](remote-access-services.md) |
| 135, 139, 445, 593 | MSRPC, NetBIOS, SMB | [Windows network services](windows-network-services.md) |
| 88, 389, 636, 3268, 3269 | Kerberos, LDAP, global catalog | [Directory services](directory-services.md) |
| 25, 110, 143, 587, 993, 995 | SMTP, POP3, IMAP | [Mail services](mail-services.md) |
| 53 | DNS | [DNS enumeration](dns-enumeration.md) |
| 111, 161/UDP, 2049, 3000–3003, 6379 | RPC, SNMP, NFS, Aerospike, Redis | [Other network services](other-services.md) |
| 1433, 3306, 5432 | MSSQL, MySQL, PostgreSQL | [Database security](../database-security/index.md) |
| 80, 443, 8080 and others | HTTP and HTTPS | [Web application enumeration](web-enumeration.md) |

## Recon → next step

- Open web port → [Web application enumeration](web-enumeration.md), then test the app.
- 445/139/389/88 open → it's AD: [Active Directory enumeration](../active-directory/enumeration.md).
- Got a shell → [Post-exploitation](../post-exploitation/index.md) + local privesc ([Linux](../linux-security/index.md), [Windows](../windows-security/index.md)).
- Internal subnet behind the host → [Tunneling and pivoting](../tunneling-and-pivoting/index.md).
