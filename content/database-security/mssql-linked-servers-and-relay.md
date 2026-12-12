---
title: Linked servers and relay
description: How a SQL Server linked-server trust chain lets a query on one instance execute with the privileges of another, and the enumeration and auditing that bounds that chain.
class: sensitive
status: unverified
related:
  - database-security/mssql
  - database-security/mssql-privilege-escalation
  - active-directory/pass-the-hash
references:
  - ms-sql-linked-servers
  - ms-sql-execute-as
  - tarlogic-mssql-rce
---

## Overview

A linked server lets one SQL Server instance run queries against another
instance as though it were a local object, which is useful for
cross-database reporting and integration but also creates a trust
relationship: a query executed through the link runs with whatever
credential the linked-server configuration was set up to use, not
necessarily the caller's own.

## Purpose

- Explain how linked-server authentication mapping determines whose
  privilege a cross-server query actually runs with.
- Explain how chaining `openquery`/`EXECUTE AT` across multiple links
  extends reach beyond the directly-configured instance.
- Give read-only enumeration for linked-server configuration and trust
  direction.

## Technical explanation

### Authentication context across a link

When a linked server is configured, its security mapping can be set to
"be made using the login's current security context," a specific
mapped login, or "without using a security context" — the second option
is the common misconfiguration: if the linked server was set up using a
sysadmin-equivalent account on the *remote* instance, any login on the
*local* instance that can reach the link via `openquery` effectively
inherits sysadmin on the remote instance, regardless of that caller's own
privilege locally. This is a privilege-escalation path across machines,
not just across databases.

### Chaining links

Because a linked server is itself a SQL Server instance that can have its
own linked servers configured, a query can chain through several links in
sequence (`EXECUTE ('...') AT LinkedServer1`, which may itself query
through `LinkedServer2`), extending reach to instances that were never
directly configured on the originally compromised server. Enumerating
the full chain, not just the directly visible links, is necessary to
understand actual blast radius.

### `EXECUTE AS`

Independent of linked servers, `EXECUTE AS LOGIN`/`EXECUTE AS USER`
within a single instance lets a lower-privileged caller run statements
under a different principal's security context where that impersonation
has been explicitly granted — most often found as a deliberate but
overly broad grant on a stored procedure, which functions as a local
privilege-escalation primitive in the same family as the cross-server
case above.

## Relevant tools

- [mssqlclient](tool:mssqlclient) for running the enumeration queries
  below interactively.
- [PowerUpSQL](tool:powerupsql) includes dedicated linked-server
  enumeration and link-chaining cmdlets.
- [SQLRecon](tool:sqlrecon) includes linked-server discovery modules.

## Safe technical references

Enumerate configured linked servers and whether each uses a login's own
context or an explicit mapped credential, without executing anything
across a link:

```sql class=assessment
EXEC sp_linkedservers;
SELECT srv.name, srv.product, ll.uses_self_credential, ll.remote_name
FROM sys.servers srv
LEFT JOIN sys.linked_logins ll ON srv.server_id = ll.server_id
WHERE srv.is_linked = 1;
```

List who has been granted `IMPERSONATE` rights on logins/users — the
precondition for `EXECUTE AS` abuse:

```sql class=assessment
SELECT pr.name AS grantee, pe.permission_name, pr2.name AS target
FROM sys.server_permissions pe
JOIN sys.server_principals pr ON pe.grantee_principal_id = pr.principal_id
JOIN sys.server_principals pr2 ON pe.major_id = pr2.principal_id
WHERE pe.permission_name = 'IMPERSONATE';
```

## Important parameters

| Setting | Meaning |
|---|---|
| Linked-server security mapping | Determines whose privilege a cross-server query runs with |
| `uses_self_credential` | 0 means an explicit, fixed credential is used regardless of caller — the common misconfiguration |
| `IMPERSONATE` permission | Grants `EXECUTE AS` capability for a specific login/user |

## Common mistakes

- Configuring a linked server with a sysadmin-equivalent fixed credential
  on the remote side, without restricting who may query through the link
  locally.
- Auditing only directly-visible linked servers and missing a multi-hop
  chain reachable through them.
- Granting broad `IMPERSONATE` rights on a stored procedure for
  convenience during development and never revisiting the grant.

## Detection opportunities

- SQL Server Audit logging cross-server query execution (`openquery`,
  `EXECUTE AT`) shows the actual trust chain being exercised in
  real time.
- A login querying through a linked server it has no legitimate business
  reason to use is a strong anomaly signal, independent of whether the
  query itself looks malicious.
- `EXECUTE AS` usage logged via Extended Events, correlated against the
  `IMPERSONATE` grant list, flags unexpected impersonation.

## Mitigation

- Configure linked servers to use the calling login's own security
  context wherever the integration use case allows, rather than a fixed
  high-privilege credential.
- Review the full linked-server chain (not just directly configured
  links) as part of any MSSQL security review.
- Restrict and regularly audit `IMPERSONATE` grants; remove any left over
  from retired application code.
