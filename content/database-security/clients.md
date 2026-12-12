---
title: Database clients
description: Native client connection and read-only enumeration for MSSQL, MySQL and PostgreSQL, and what each client's output actually confirms before any privileged check.
class: assessment
status: unverified
related:
  - database-security/index
  - database-security/mssql
  - database-security/mysql-and-postgresql
references:
  - ms-sql-securing
  - mysql-client
  - postgres-psql
---

## Overview

Each major database engine ships a native client capable of connecting,
authenticating, and running read-only metadata queries without any
third-party tooling. Establishing connectivity and basic version/role
enumeration with these clients is the correct starting point before
reaching for any engine-specific escalation technique covered elsewhere
in this section.

## Purpose

- Connect to each engine with its native or near-native client.
- Confirm server version, current user, and current privilege level.
- Establish a baseline before moving to engine-specific pages.

## Technical explanation

MSSQL's `sqlcmd` and the Impacket `mssqlclient.py` equivalent both speak
TDS directly and work equally well with SQL authentication or a captured
NTLM hash, which matters because MSSQL deployments frequently run in
mixed-authentication mode (see [SQL Server](mssql.md)). MySQL's and
PostgreSQL's native CLI clients (`mysql`, `psql`) are the reference
implementations for each engine's own protocol and are preferred over
third-party reimplementations for straightforward connection testing. In
every case, the first useful queries are the same in spirit: what version
is running, what account authenticated, and what that account's granted
privileges actually are — none of which require any special access
beyond a valid login.

## Relevant tools

- [mssqlclient](tool:mssqlclient) (Impacket) for MSSQL, supporting SQL
  auth, Windows auth, and NTLM hash authentication.
- [MySQL client](tool:mysql-client) for MySQL/MariaDB.
- [psql](tool:psql) for PostgreSQL.

## Safe technical references

Connect and confirm version/user for each engine:

```bash class=assessment
# MSSQL (Impacket)
mssqlclient.py DOMAIN/USER:PASSWORD@TARGET_IP -windows-auth
```

```sql class=assessment
-- once connected to MSSQL
SELECT @@version;
SELECT SYSTEM_USER, IS_SRVROLEMEMBER('sysadmin');
```

```bash class=assessment
mysql -h TARGET_IP -u USERNAME -p
```

```sql class=assessment
-- once connected to MySQL
SELECT version();
SELECT CURRENT_USER();
SHOW GRANTS FOR CURRENT_USER();
```

```bash class=assessment
psql -h TARGET_IP -U USERNAME -d postgres
```

```sql class=assessment
-- once connected to PostgreSQL
SELECT version();
SELECT current_user;
SELECT rolname, rolsuper FROM pg_roles WHERE rolname = current_user;
```

## Important parameters

| Flag/query | Meaning |
|---|---|
| `-windows-auth` (mssqlclient) | Authenticate using Windows/domain credentials rather than SQL auth |
| `IS_SRVROLEMEMBER('sysadmin')` | Confirms whether the current MSSQL login holds the highest server role |
| `rolsuper` (PostgreSQL) | Confirms whether the current role has superuser privilege |

## Common mistakes

- Skipping the version/privilege check and jumping straight to
  engine-specific exploitation, when the actual privilege level
  determines which pages in this section even apply.
- Assuming SQL-authenticated access and Windows-authenticated access to
  MSSQL carry the same privilege; they are evaluated against entirely
  separate login mappings.

## Detection opportunities

- Database engines generally log connection attempts and failed
  authentications; a spike in failed logins from one source, or logins
  from an unfamiliar source host, is the baseline signal for all three
  engines.
- MSSQL Audit (see [SQL Server](mssql.md)) can log every login and the
  privilege level it resolved to, which is the most direct way to catch
  unexpected role elevation.

## Mitigation

- Restrict database engine ports to application hosts only via network
  segmentation; a database engine reachable from a general user network
  is itself a finding independent of any specific vulnerability.
- Enable connection and authentication auditing on all three engines and
  alert on failed-login bursts and unexpected privilege-level logins.
