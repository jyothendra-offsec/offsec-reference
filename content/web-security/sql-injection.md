---
title: SQL injection
description: How SQL injection works — error-based, UNION, boolean and time-based blind techniques, authentication bypass, SQL truncation and dialect differences across MySQL, MariaDB, SQL Server and Oracle — with parameterized-query fixes, database hardening and detection.
class: sensitive
status: unverified
related:
  - web-security/index
  - database-security/index
  - database-security/clients
  - database-security/mssql
  - database-security/mysql-and-postgresql
  - credentials/ntlm
references:
  - cwe-89
  - owasp-cs-sqli
  - owasp-cs-query-param
  - portswigger-sqli
  - php-pdo-prepared
  - mysql-information-schema
  - mysql-system-schema
  - mysql-secure-file-priv
  - mysql-privileges
  - ms-sql-system-databases
  - ms-sql-xp-cmdshell
  - attack-t1190
  - attack-t1213
  - owasp-crs
  - owasp-wstg
  - payloadsallthethings
  - tarlogic-mssql-rce
  - pat-mssql-injection
  - pat-mysql-injection
  - perspectiverisk-mssql
  - whatbe-mariadb-example
  - securityidiots-oracle-union
---

## Overview

SQL injection happens when user input is concatenated into a query so that it
changes the query's structure rather than being treated as a value. Depending
on the database account and features enabled, it allows reading or changing
data, bypassing logins, writing files and running operating-system commands.

## Purpose

- Understand the main injection techniques and what each relies on.
- Know the dialect differences that matter when reading findings.
- Fix the root cause with parameterized queries and limit impact with
  database configuration.

## Technical explanation

### How SQL injection works

The source notes include a vulnerable PHP login page. The pattern below shows
the same flaw: the query text is built from request parameters.

```php class=lab-concept
// Vulnerable: request values become part of the SQL text
$sql = "SELECT id FROM users WHERE username = '" . $_POST['username'] .
       "' AND password = '" . $_POST['password'] . "'";
$result = $mysqli->query($sql);
```

A quote in the input closes the string literal early, and whatever follows is
parsed as SQL. The fix is to send the query and the values separately, so
values can never be parsed as SQL (and to store password hashes, not
passwords):

```php class=defensive
$stmt = $pdo->prepare('SELECT id, password_hash FROM users WHERE username = ?');
$stmt->execute([$_POST['username']]);
$row = $stmt->fetch();
if ($row && password_verify($_POST['password'], $row['password_hash'])) {
    // authenticated
}
```

### Injection techniques

| Technique | What it relies on | How results come back |
|---|---|---|
| Error-based | Database errors shown to the user | Data appears inside error messages |
| UNION-based | Query output rendered on the page | Extra rows from a `UNION SELECT` with the same number of columns |
| Boolean-based blind | Page differs for true and false conditions | One bit per request, compared response by response |
| Time-based blind | No visible difference | A conditional delay reveals true or false |
| Stacked queries | Driver accepts several statements per call | Separate statements run (common on SQL Server) |
| Out-of-band | Database can make network requests | Data or authentication sent to another host |

UNION-based testing first finds the column count and which columns are
displayed, then reads metadata (database names, tables, columns) and finally
data. Blind techniques extract the same information one character at a time,
which is why the source automates them with wfuzz loops.

### Authentication bypass

When a login query is built as above, input that closes the string and adds an
always-true condition, followed by a comment marker, removes the password check
from the query. Comment syntax differs by dialect: `#` and `-- ` (with a
trailing space) in MySQL and MariaDB, `--` in SQL Server and Oracle.

### Dialect differences

| Item | MySQL / MariaDB | SQL Server | Oracle |
|---|---|---|---|
| Version | `VERSION()`, `@@version` | `@@version` | `v$version` view |
| Row limiting | `LIMIT <offset>, <count>` | `TOP <n>`, `OFFSET ... FETCH` | `FETCH FIRST <n> ROWS ONLY`, `ROWNUM` |
| Metadata | `information_schema` | `sys.*` views, `INFORMATION_SCHEMA` | `all_tables`, `all_tab_columns`, `all_users` |
| Constant table | Not needed | Not needed | `dual` (every `SELECT` needs a `FROM`) |
| String concatenation | `CONCAT()` | `+`, `CONCAT()` | `\|\|` |

The source's MSSQL examples use `LIMIT` in one data-extraction query; SQL
Server does not support `LIMIT` (use `TOP`).

### Default databases

| Database server | System databases |
|---|---|
| SQL Server | `master` (instance configuration), `msdb` (SQL Server Agent), `model` (template for new databases), `tempdb` (temporary objects), `resource` (hidden, read-only system objects) |
| MySQL | `mysql` (users, privileges), `information_schema` (metadata), `performance_schema` (runtime instrumentation), `sys` (views over performance data) |

Findings that list only these databases mean the application's own database
was not reached.

### SQL truncation

If a column holds 20 characters and the database silently truncates longer
input, registering a user name made of an existing name, padding spaces and
extra characters can store a value that compares equal to the existing account.
MySQL truncates silently only when strict SQL mode is off; strict mode, on by
default since MySQL 5.7, rejects the insert instead. Unique constraints and
`NO PAD` collations (the MySQL 8.0 default) also prevent it.

### From injection to the operating system

What an injection can reach beyond data depends on the database account:

- **SQL Server**: `xp_cmdshell` runs commands but is disabled by default and
  needs `sysadmin` (or a granted proxy) to enable; `xp_dirtree` and similar
  procedures make the server connect to a UNC path, exposing its NTLM
  authentication. See [SQL Server](../database-security/mssql.md) and
  [NTLM](../credentials/ntlm.md).
- **MySQL**: `SELECT ... INTO OUTFILE` writes files if the account has the
  `FILE` privilege and `secure_file_priv` allows the folder; writing into a web
  root creates a web shell. User-defined functions load native libraries. See
  [MySQL and PostgreSQL](../database-security/mysql-and-postgresql.md).

## Relevant tools

| Tool | Use here |
|---|---|
| [Burp Suite](tool:burp-suite) | Find injectable parameters, compare responses |
| [wfuzz](tool:wfuzz) | The source's tool for column counting and blind extraction loops |
| [mysql client](tool:mysql-client), [mssqlclient.py](tool:mssqlclient) | Direct database access when credentials are known |
| [SQLRecon](tool:sqlrecon), [PowerUpSQL](tool:powerupsql) | SQL Server assessment (see Database security) |

## Safe technical references

Check whether a MySQL server runs in strict mode and where it allows file
export (an empty `secure_file_priv` means anywhere):

```bash class=administration
mysql -u <user> -p -e "SELECT @@GLOBAL.sql_mode, @@GLOBAL.secure_file_priv;"
```

List MySQL accounts that hold the `FILE` privilege:

```bash class=defensive
mysql -u <user> -p -e "SELECT user, host FROM mysql.user WHERE File_priv = 'Y';"
```

Search access logs for common injection markers, including URL-encoded
spaces:

```bash class=defensive
grep -iE 'union(%20|\+|%2b|/\*\*/|\s)+(all(%20|\+|\s)+)?select|sleep(%20)?\(|waitfor(%20|\+|\s)+delay|benchmark\(|information_schema' <access-log>
```

## Important parameters

| Setting | Recommended | Effect |
|---|---|---|
| Application database account | Only the tables and statements the application needs | Limits what an injection can read or change |
| MySQL `sql_mode` | Includes `STRICT_TRANS_TABLES` | Rejects over-long values (stops truncation) |
| MySQL `secure_file_priv` | A dedicated folder, or `NULL` to disable | Restricts `INTO OUTFILE` and `LOAD_FILE()` |
| MySQL `FILE` privilege | Not granted to application accounts | Blocks file read and write |
| SQL Server `xp_cmdshell` | Disabled (default) | Blocks command execution from SQL |
| Error display | Generic errors to users | Removes error-based extraction |

## Common mistakes

- Escaping quotes instead of parameterizing. Numeric parameters and
  identifiers (column names in `ORDER BY`) need no quotes to be injectable;
  identifiers need an allowlist.
- Running time-based tests with long delays against production; they tie up
  database connections.
- Using automated extraction on login forms without agreement; it can lock
  accounts and fill logs.
- Reading only `information_schema` on SQL Server or Oracle, which use
  different catalog views.

## Detection opportunities

- OWASP CRS rule group 942 (SQL injection).
- Spikes in database syntax errors in application logs from one client.
- Requests whose response time tracks a parameter value (time-based tests).
- Database audit: `sp_configure` changes and `xp_cmdshell` use (SQL Server
  Audit), queries against metadata tables from application accounts, files
  written by the database service into web roots.
- Outbound SMB (445) from database servers after `xp_dirtree` or
  `xp_fileexist` calls.

## Mitigation

- Use parameterized queries or stored procedures without dynamic SQL, in every
  data-access path.
- Allowlist identifiers such as sort columns and table names.
- Give each application a least-privilege database account; never `sa` or
  `root`.
- Hide database errors from users and log them server-side.
- Keep strict SQL mode, restrict `secure_file_priv`, leave `xp_cmdshell` off.
- Hash passwords with a slow, salted algorithm so a data leak does not reveal
  them.
