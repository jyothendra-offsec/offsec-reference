---
title: SQL Server
description: Why xp_cmdshell, CLR integration and OLE Automation turn SQL Server administrative access into host command execution, and the configuration checks and auditing that control each.
class: sensitive
status: unverified
related:
  - database-security/clients
  - database-security/mssql-privilege-escalation
  - database-security/mssql-linked-servers-and-relay
references:
  - ms-sql-xp-cmdshell
  - ms-sql-ole-automation
  - ms-sql-clr-strict
  - ms-sql-auth-mode
  - pat-mssql-injection
---

## Overview

Microsoft SQL Server deliberately exposes several extension mechanisms
that reach outside the database engine itself — command execution,
scripting languages, and automation of other COM objects. These are
documented, optional features intended for legitimate administrative and
integration use; the security issue is that each is also a direct path
from "sysadmin-level database access" to "command execution on the
underlying host" when enabled and reachable by an attacker who has
reached sysadmin, whether through weak credentials, SQL injection, or a
privilege-escalation chain covered elsewhere in this section.

## Purpose

- Explain the three main command-execution-adjacent features and their
  sysadmin precondition.
- Explain SQL Server's two authentication modes and why mixed mode
  widens the attack surface.
- Give read-only checks for each feature's current configuration state.

## Technical explanation

### `xp_cmdshell`

This extended stored procedure runs an arbitrary shell command with the
privileges of the SQL Server service account, and requires sysadmin
(or explicit grant) to invoke — it is disabled by default in modern SQL
Server installations precisely because of this. Its presence as an
*enabled* feature on a given instance, for an attacker who has reached
sysadmin through any means, converts database access directly into host
command execution.

### CLR integration

SQL Server can load and execute .NET assemblies as stored procedures.
"CLR strict security" (enabled by default from SQL Server 2017 onward)
requires such assemblies to be signed or marked `SAFE`/trusted before
they load, specifically to prevent a sysadmin-level attacker from loading
arbitrary unmanaged code via a crafted assembly. Where this setting has
been relaxed for a legacy application, the same host-code-execution
outcome as `xp_cmdshell` becomes available via a different route.

### OLE Automation Procedures

These extended procedures let T-SQL instantiate and call methods on COM
objects, which can be chained to reach filesystem or scripting objects
and, from there, the same host-level impact. Like `xp_cmdshell`, this
feature requires sysadmin to invoke and is disabled by default.

### Authentication mode

SQL Server supports Windows-only authentication or "mixed mode" (SQL
logins alongside Windows logins). Mixed mode widens the credential-attack
surface because SQL logins are independent of domain password policy and
lockout enforcement, and because a weak or legacy `sa` password is a
common, standalone finding independent of any of the above features.

## Relevant tools

- [mssqlclient](tool:mssqlclient) (Impacket) for interactive connection
  and read-only configuration queries.
- [PowerUpSQL](tool:powerupsql) for broader MSSQL security auditing,
  including configuration and privilege enumeration.
- [SQLRecon](tool:sqlrecon) for structured MSSQL reconnaissance.

## Safe technical references

Check whether each feature is currently enabled, without enabling or
invoking anything:

```sql class=assessment
SELECT name, value_in_use FROM sys.configurations
WHERE name IN ('xp_cmdshell', 'Ole Automation Procedures', 'clr enabled', 'clr strict security');
```

Confirm the server's authentication mode:

```sql class=assessment
SELECT SERVERPROPERTY('IsIntegratedSecurityOnly') AS windows_auth_only;
```

Confirm whether the current login holds sysadmin, the precondition for
every feature above:

```sql class=assessment
SELECT IS_SRVROLEMEMBER('sysadmin');
```

## Important parameters

| Setting | Meaning |
|---|---|
| `xp_cmdshell` | Enabled/disabled state for direct shell-command execution |
| `Ole Automation Procedures` | Enabled/disabled state for COM-object automation |
| `clr strict security` | Whether CLR assemblies must be signed/trusted to load |
| `IsIntegratedSecurityOnly` | 1 = Windows-only auth; 0 = mixed mode (SQL logins also accepted) |

## Common mistakes

- Treating a disabled `xp_cmdshell` as closing the whole command-execution
  risk class, when OLE Automation and relaxed CLR strict security offer
  equivalent paths.
- Leaving mixed-mode authentication enabled for legacy application
  compatibility long after the application that required it is retired.
- Overlooking that all of the above require sysadmin first; the actual
  highest-value finding is often how sysadmin was reached (see
  [SQL Server privilege escalation](mssql-privilege-escalation.md)), not
  the feature itself.

## Detection opportunities

- SQL Server Audit (or Extended Events) logging `xp_cmdshell` invocation,
  configuration changes to any of the settings above, or OLE Automation
  procedure calls, catches abuse at the moment it happens.
- A spike in failed SQL-authenticated logins, in a mixed-mode
  environment, is the authentication-mode-specific signal.
- Unexpected child processes spawned by `sqlservr.exe` are a strong
  host-level indicator of `xp_cmdshell` or OLE Automation abuse.

## Mitigation

- Keep `xp_cmdshell` and OLE Automation Procedures disabled unless a
  specific, documented operational need exists, and audit their state
  on a schedule.
- Keep CLR strict security enabled; require signed assemblies for any
  CLR stored procedure.
- Prefer Windows-only authentication where feasible; where mixed mode is
  required, enforce strong password policy on SQL logins specifically,
  since domain policy does not apply to them.
- Enable SQL Server Audit on sysadmin role changes and on the specific
  features documented above.
