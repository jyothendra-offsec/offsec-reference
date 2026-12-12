---
title: Database security
description: Why a reachable database engine is both a data-exposure risk and, via trusted links and privileged stored procedures, a path to host and domain compromise, and how this section's pages are ordered.
class: assessment
status: unverified
related:
  - information-gathering/other-services
  - web-security/sql-injection
  - active-directory/index
references:
  - ms-sql-securing
  - mysql-security
  - postgres-client-auth
---

## Overview

Database engines are frequently reachable directly on the network (MSSQL
on 1433, MySQL on 3306, PostgreSQL on 5432) rather than only through an
application layer, and each engine exposes administrative capability —
command execution extensions, linked-server trust chains, file read/write
functions — that goes well beyond simple data retrieval once an attacker
holds valid credentials or an authenticated application-layer injection
point. This section covers client connection and enumeration, then the
specific privileged features of each major engine.

## Suggested order of checks

1. Connect and enumerate with the appropriate native client — see
   [Database clients](clients.md).
2. For Microsoft SQL Server specifically, review authentication mode and
   privileged configuration options — see [SQL Server](mssql.md).
3. Where linked servers are configured, assess the trust chain they
   create — see [Linked servers and relay](mssql-linked-servers-and-relay.md).
4. Review the privilege-escalation paths particular to SQL Server role
   and ownership chaining — see
   [SQL Server privilege escalation](mssql-privilege-escalation.md).
5. For MySQL and PostgreSQL, apply the equivalent file and privilege
   checks for each engine — see
   [MySQL and PostgreSQL](mysql-and-postgresql.md).

## Pages in this section

| Page | Covers |
|---|---|
| [Database clients](clients.md) | Native client connection and read-only enumeration across engines |
| [SQL Server](mssql.md) | MSSQL authentication modes, `xp_cmdshell`, CLR and OLE Automation |
| [Linked servers and relay](mssql-linked-servers-and-relay.md) | Cross-server trust chains and `EXECUTE AS` impersonation |
| [SQL Server privilege escalation](mssql-privilege-escalation.md) | Server/database role chaining and ownership-based escalation |
| [MySQL and PostgreSQL](mysql-and-postgresql.md) | Privilege model, file read/write functions, and secure-configuration checks for both engines |

## Sources

This section migrates the database-assessment material referenced from
`web-security/sql-injection.md` and `information-gathering/other-services.md`
into standalone pages, consistent with how this repository treats a topic
broad enough to need its own section.
