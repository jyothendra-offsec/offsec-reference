---
title: MySQL and PostgreSQL
description: How each engine's privilege model, file read/write functions and client-authentication configuration determine the gap between "authenticated user" and "host-level access," with read-only checks for each.
class: sensitive
status: unverified
related:
  - database-security/clients
  - database-security/mssql
references:
  - mysql-privileges
  - mysql-secure-file-priv
  - mysql-system-schema
  - postgres-roles
  - postgres-client-auth
---

## Overview

MySQL (and MariaDB) and PostgreSQL both expose privileged file and
system-level functions distinct from their core data-query surface, and
both gate everything behind a privilege/role model that is easy to grant
too broadly during application setup. The specific mechanisms differ
from SQL Server's, but the underlying pattern — a privileged function
plus an over-broad grant equals host-level reach — is the same.

## Purpose

- Explain MySQL's `FILE` privilege and `secure_file_priv` setting.
- Explain PostgreSQL's role attributes and large-object/`COPY` file
  access.
- Explain client-authentication configuration (`pg_hba.conf` and MySQL's
  equivalent) and why it is a separate control from in-database
  privilege.

## Technical explanation

### MySQL `FILE` privilege

An account granted the `FILE` privilege can read and write arbitrary
files on the host filesystem via `LOAD_FILE()` and `SELECT ... INTO
OUTFILE`, limited to what the `secure_file_priv` system variable permits
— when that variable is empty (rather than restricted to a specific
directory or disabled entirely), the account can read or write anywhere
the MySQL server process itself has filesystem access, which on many
deployments overlaps with the web application's own document root,
making arbitrary file write a path to web shell placement.

### PostgreSQL roles and file access

PostgreSQL's privilege model is role-based, and a role with the
`SUPERUSER` attribute bypasses all permission checks entirely — comparable
to MySQL's `FILE` privilege but broader, since PostgreSQL superuser also
grants the ability to create extensions, some of which (depending on what
is installed) can reach host command execution directly. Even without
superuser, the `COPY` command (and large-object functions) can read or
write server-side files if the connecting role has been granted
filesystem access via `pg_read_server_files`/`pg_write_server_files`
default roles.

### Client authentication configuration

Independent of in-database privilege, both engines gate *which hosts and
which authentication methods* may even attempt to authenticate:
PostgreSQL's `pg_hba.conf` and MySQL's user-host binding
(`'user'@'host'`) both can be configured too permissively — a `trust`
authentication method in `pg_hba.conf`, or a MySQL account bound to `%`
(any host) with a weak password, each remove a layer of control that
exists independently of what privileges the account holds once
connected.

## Relevant tools

- [MySQL client](tool:mysql-client) for direct connection and the
  queries below.
- [psql](tool:psql) for direct connection and the queries below.

## Safe technical references

Check `FILE` privilege and `secure_file_priv` configuration in MySQL:

```sql class=assessment
SELECT user, host, File_priv FROM mysql.user WHERE File_priv = 'Y';
SHOW VARIABLES LIKE 'secure_file_priv';
```

Check role attributes in PostgreSQL, specifically `rolsuper` and file
access defaults:

```sql class=assessment
SELECT rolname, rolsuper, rolcreaterole, rolcreatedb FROM pg_roles;
SELECT r.rolname FROM pg_auth_members m
JOIN pg_roles r ON m.roleid = r.oid
WHERE r.rolname IN ('pg_read_server_files', 'pg_write_server_files');
```

Review client-authentication configuration without connecting as any
restricted role (read the configuration, do not modify it):

```sql class=assessment
-- PostgreSQL: current effective pg_hba.conf rules
SELECT * FROM pg_hba_file_rules;
```

```sql class=assessment
-- MySQL: account host bindings worth reviewing for overly broad '%'
SELECT user, host FROM mysql.user WHERE host = '%';
```

## Important parameters

| Setting | Meaning |
|---|---|
| MySQL `FILE` privilege | Grants `LOAD_FILE()`/`INTO OUTFILE` filesystem read/write |
| `secure_file_priv` | Restricts or disables the directories the `FILE` privilege can reach |
| PostgreSQL `rolsuper` | Bypasses all permission checks for that role |
| `pg_read_server_files`/`pg_write_server_files` | Default roles granting file access to `COPY`/large objects without full superuser |
| `pg_hba.conf` method | Authentication method (e.g. `trust`, `md5`, `scram-sha-256`) per host/database/user rule |

## Common mistakes

- Leaving `secure_file_priv` empty in MySQL, treating `FILE` privilege
  restriction as sufficient on its own.
- Granting `pg_read_server_files`/`pg_write_server_files` to an
  application role for a narrow feature need, without scoping it further.
- Using `trust` authentication in `pg_hba.conf` for any network-reachable
  host, which accepts any claimed username with no password check at all.

## Detection opportunities

- MySQL general query log or audit plugin entries for `LOAD_FILE`/
  `INTO OUTFILE` from an account that should not need filesystem access
  are a direct signal.
- PostgreSQL log statements for `COPY ... TO/FROM PROGRAM` or large-object
  access from an unexpected role are the PostgreSQL equivalent.
- Authentication log entries showing a connection accepted via `trust` or
  from an unexpected host pattern (`%` binding in MySQL) indicate the
  client-authentication layer is under-restricted, independent of any
  specific abuse observed yet.

## Mitigation

- Set `secure_file_priv` to a specific, non-web-accessible directory or
  disable it entirely where the `FILE` privilege is not operationally
  required.
- Grant `SUPERUSER` and the server-file default roles in PostgreSQL only
  to accounts that genuinely require them, and audit the grant list
  regularly.
- Replace `trust` authentication with `scram-sha-256` (PostgreSQL) and
  avoid binding MySQL accounts to `%` where a specific host list is
  known.
