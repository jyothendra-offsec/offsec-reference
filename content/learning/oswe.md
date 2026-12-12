---
title: "OSWE study map"
description: "WEB-300 | Source-assisted review and authorization tests"
class: administration
type: overview
related:
  - "web/access-decisions"
  - "reporting/retest"
---

## Prerequisites

Read server-side routing, middleware and database queries. Use a local Python application you maintain with a checked-in test suite and synthetic tenant fixtures.

## 1. Trace a route to its policy

Locate the invoice export handler and its legitimate authorization check. Adjust these example directories and identifiers to match your application.

```bash
rg -n 'export_invoice|authorize_invoice|tenant_id' app tests
```

In your notes, link the route registration, handler, policy call and data-access method. Record where the server establishes the account and tenant. Use the [web authorization reference](../web/access-decisions.md) to compare the read and export paths.

## 2. Test both authorization outcomes

Write two local fixture tests in `tests/test_invoice_export.py`. Give one user an invoice in their own tenant and assert that its export succeeds. Give a second test the same user and an invoice owned by another synthetic tenant. Assert the application's specified denial status and an empty protected payload.

```bash
python -m pytest -q tests/test_invoice_export.py
```

Record the two results against the application revision. An authorization check that denies both requests would fail the first test.

## 3. Leave a code-level retest record

Identify the policy call that owns the access decision and name the regression test that enforces it. Use the [reporting and retest guide](../reporting/retest.md) to give the reviewer the revision, test command, and expected outcomes.

## Course reference

[OffSec WEB-300](https://www.offsec.com/courses/web-300/). Independent study map reviewed 2026-12-11.
