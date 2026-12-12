---
title: Broken access control and IDOR
description: Insecure direct object references — finding object identifiers in URLs, APIs and front-end code, why encoding and hashing identifiers is not access control, comparing roles with two test accounts, insecure API calls — plus detection and server-side authorization.
class: sensitive
status: unverified
related:
  - web-security/index
  - web-security/cross-site-scripting
  - information-gathering/web-enumeration
  - web-security/sql-injection
references:
  - cwe-639
  - cwe-862
  - owasp-cs-idor
  - owasp-cs-authz
  - owasp-api-bola
  - portswigger-access-control
  - owasp-top-ten
  - owasp-wstg
  - attack-t1190
  - attack-t1213
---

## Overview

An insecure direct object reference (IDOR) exists when an application uses an
identifier from the request (a file ID, user ID or order number) to fetch an
object and does not check that the current user may access that object.
Changing `download.php?file_id=123` to `124` and receiving another user's file
is the textbook case. IDOR is one form of broken access control, the top
category in the OWASP Top 10 (2021).

## Purpose

- Find object references and test them with accounts you were given.
- Understand why obscuring identifiers does not fix the flaw.
- Detect enumeration and fix authorization on the server.

## Technical explanation

### Finding object references

Object references appear in URL parameters (`?uid=1`), path segments
(`/api/users/1`), file names (`/documents/Invoice_1_09_2021.pdf`), request
bodies and cookies. The source notes study each request made while using the
application, then check whether a reference to one's own object can be swapped
for another. When file names embed a user ID, the source scripts the listing
and download of every user's documents; in an assessment, demonstrating
access to one object that belongs to a second test account is enough.

### References in front-end code

Single-page applications often ship every API call in their JavaScript,
including administrator functions that are never called for normal users.
Reading the front-end code (AJAX or `fetch` calls) reveals these endpoints and
their parameters; the source's example is a password-change call that also
sends an `is_admin` field. Hiding a button is not authorization; the server must
refuse the call.

### Encoded and hashed references

Encoding or hashing an identifier does not protect it when the input is
predictable:

| Reference in the source | What it is |
|---|---|
| `ZmlsZV8xMjMucGRm` | Base64 of `file_123.pdf` |
| `c81e728d9d4c2f636f067f89cc14862c` | MD5 of the string `2` (the source presents it as a hash of `file_123.pdf`, which it is not) |

If the front-end code shows how the value is computed (the source's example
sends `CryptoJS.MD5('file_1.pdf')` in an AJAX call), anyone can compute it for
other files.
Random identifiers (UUIDs) make guessing harder but are still not access
control: identifiers leak through URLs, logs and shared links.

### Comparing user roles

Register or obtain two accounts with different roles. Capture a request that
works for the more privileged account and replay it with the other account's
session. If it succeeds, the application only checks that a session exists,
not what it may access. This also finds function-level flaws, such as a
standard user calling an administrator endpoint.

### Insecure APIs

APIs that update objects often accept the object's owner and role in the
request body; the source's example is a profile object with `uid`, `uuid`,
`role`, name, e-mail and description fields. If the server trusts these
fields, a user can edit another user's profile or raise their own role (mass
assignment). The source tests changing both the ID in the URL and the ID or
role in the body.

## Relevant tools

| Tool | Use here |
|---|---|
| [Burp Suite](tool:burp-suite) | Capture requests per account and replay them with the other session |
| [cURL](tool:curl) | Replay a single request with a different session (below) |
| [ffuf](tool:ffuf), [wfuzz](tool:wfuzz) | Fuzz identifier values in an agreed range |

## Safe technical references

Decode a Base64 reference, or compute the MD5 of a candidate value, to see
whether a reference is predictable:

```bash class=administration
printf '%s' 'ZmlsZV8xMjMucGRm' | base64 -d
```

```bash class=administration
printf '%s' '2' | md5sum
```

Replay a request for an object owned by test account A using the session
cookie of test account B. A `200` with A's data is an IDOR; `403` or `404` is
the expected result:

```bash class=assessment
curl -s -o /dev/null -w '%{http_code}\n' -H 'Cookie: <session-cookie-of-account-b>' 'https://<host>/api/documents/<object-id-of-account-a>'
```

## Important parameters

| Element | What to check |
|---|---|
| Object ID in path or query | Server checks ownership or tenancy for every request |
| Owner, user or role fields in bodies | Server ignores them or derives them from the session |
| HTTP method | Read access checked does not imply write and delete are checked |
| Front-end-only functions | Server enforces the role on each endpoint |

## Common mistakes

- Testing with only one account. IDOR is proven by crossing between two
  identities, ideally both owned by the tester.
- Downloading every object once the flaw is confirmed. Collect the minimum
  evidence; mass access is a data breach, even in a test.
- Treating UUIDs or hashes as the fix.
- Checking only `GET`. Update and delete operations are often less protected.

## Detection opportunities

- One session requesting many sequential object IDs, or IDs belonging to many
  different owners.
- Rising `403` and `404` rates on object endpoints from one client.
- Application audit logs recording access where the object's owner differs from
  the requesting user (requires the application to log both).
- API gateway anomaly alerts for unusual request volume per user.

## Mitigation

- Check authorization on the server for every object access, using the
  identity from the session, never from the request.
- Deny by default and centralise authorization logic (middleware or a policy
  layer) instead of checking per handler.
- Scope database queries by owner or tenant (`... WHERE id = ? AND owner_id = ?`).
- Ignore client-supplied owner and role fields; bind only allowlisted fields.
- Add automated tests that call every endpoint as an unauthorized user.
