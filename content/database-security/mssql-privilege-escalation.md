---
title: SQL Server privilege escalation
description: How server and database role membership, ownership chaining, and the TRUSTWORTHY database property combine into paths from a low-privilege login to sysadmin, and the checks that find each.
class: sensitive
status: unverified
related:
  - database-security/mssql
  - database-security/mssql-linked-servers-and-relay
  - active-directory/acl-abuse
references:
  - ms-sql-server-roles
  - ms-sql-trustworthy
  - ms-sql-system-databases
---

## Overview

Reaching sysadmin on SQL Server from a lower-privileged login does not
usually require a software vulnerability — it more often follows from
normal, documented features (server roles, database ownership, the
`TRUSTWORTHY` property) combined in a way nobody reviewed end to end.
This mirrors the permission-chaining pattern covered for Active Directory
in [ACL abuse](../active-directory/acl-abuse.md): no single grant looks
dangerous in isolation, but the combination forms a path.

## Purpose

- Explain the fixed server and database roles relevant to escalation.
- Explain ownership chaining and the `TRUSTWORTHY` property specifically.
- Give read-only queries that reveal an escalation path without
  exploiting it.

## Technical explanation

### Server and database roles

SQL Server's fixed server roles (`sysadmin`, `securityadmin`,
`serveradmin`, and others) and fixed database roles (`db_owner`,
`db_ddladmin`, and others) each grant a specific, documented capability
set. `securityadmin` specifically can grant permissions to any login,
including itself — which means a `securityadmin` member can grant
themselves (or anyone) `sysadmin`, making `securityadmin` membership
functionally equivalent to sysadmin even though it is a separate, lower
role on paper.

### Ownership chaining

When a stored procedure, view, or function is owned by a different,
higher-privileged principal than the user calling it, SQL Server does not
re-check the caller's permissions on the objects the procedure touches —
only on the procedure itself. A procedure created by `dbo` that performs
sensitive operations, if callable by a low-privileged user, grants that
user the owner's effective reach for whatever the procedure does,
without any explicit `GRANT` to the caller for the underlying objects.

### `TRUSTWORTHY` and cross-database ownership chaining

The `TRUSTWORTHY` database property, when set, lets database-level
ownership chaining extend across database boundaries using modules
signed with a certificate trusted at the instance level, or lets a
module in that database access instance-level resources under the
database owner's context. A database with `TRUSTWORTHY` enabled and
owned by a sysadmin-equivalent login is therefore a path from "control
over that single database" to instance-wide sysadmin, which is why
Microsoft's own guidance is to leave `TRUSTWORTHY` off except where a
specific, reviewed feature requires it.

## Relevant tools

- [PowerUpSQL](tool:powerupsql) includes dedicated privilege-escalation-
  path discovery (`Get-SQLServerLink`, role/ownership enumeration
  cmdlets).
- [SQLRecon](tool:sqlrecon) includes role and ownership enumeration
  modules.
- [mssqlclient](tool:mssqlclient) for running the queries below directly.

## Safe technical references

List server-role membership, specifically flagging `securityadmin`:

```sql class=assessment
SELECT pr.name, rl.name AS server_role
FROM sys.server_role_members rm
JOIN sys.server_principals pr ON rm.member_principal_id = pr.principal_id
JOIN sys.server_principals rl ON rm.role_principal_id = rl.principal_id;
```

List databases with `TRUSTWORTHY` enabled and their owner:

```sql class=assessment
SELECT name, owner_sid, is_trustworthy_on
FROM sys.databases
WHERE is_trustworthy_on = 1;
```

Identify stored procedures where the owner differs from a low-privileged
caller's own permissions, to find ownership-chaining candidates, read
only:

```sql class=assessment
SELECT o.name AS procedure_name, u.name AS owner
FROM sys.objects o
JOIN sys.database_principals u ON o.principal_id = u.principal_id
WHERE o.type = 'P';
```

## Important parameters

| Item | Meaning |
|---|---|
| `securityadmin` | Can grant permissions to any login, including sysadmin, to anyone |
| `is_trustworthy_on` | Whether cross-database ownership chaining/signed-module trust is enabled for that database |
| Ownership chaining | Permission check happens only at the calling object, not on objects it touches with the same owner |

## Common mistakes

- Treating `securityadmin` as a meaningfully lower-privilege role than
  `sysadmin`, when it can grant itself sysadmin directly.
- Enabling `TRUSTWORTHY` to fix a cross-database permission error without
  reviewing what that database's owner is actually trusted to do
  instance-wide as a result.
- Auditing fixed-role membership but not reviewing ownership chains built
  up over time by application deployment scripts.

## Detection opportunities

- SQL Server Audit on server-role membership changes, especially grants
  into `sysadmin` or `securityadmin`, catches escalation at the moment
  it is configured.
- A change to the `TRUSTWORTHY` property is rare and deliberate; alert on
  it the same way as a sysadmin role change.
- Extended Events capturing permission checks that succeed via ownership
  chaining (rather than an explicit grant) surface chains worth reviewing
  even before they are abused.

## Mitigation

- Treat `securityadmin` membership with the same sensitivity as
  `sysadmin` in access reviews.
- Leave `TRUSTWORTHY` disabled except for a specific, reviewed feature
  requirement, and review its owner's privilege whenever it must be
  enabled.
- Periodically audit stored-procedure and view ownership for chains that
  grant a low-privileged caller unreviewed reach into higher-privileged
  objects.
