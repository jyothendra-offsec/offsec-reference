---
title: "OSWA study map"
description: "WEB-200 | HTTP and browser-observed behavior"
class: administration
type: overview
related:
  - "web/access-decisions"
  - "reporting/retest"
---

## Prerequisites

Understand HTTP methods, status codes and cookies. Use your own web application on localhost with signed-out and signed-in views and predictable fixture routes. Work from requests and responses.

## 1. Record an HTTP baseline

Compare a public route with an endpoint intended to require a session. Adapt the paths to your local app. These commands show the status line and response headers without printing the response body.

```bash
curl -sS -D - -o /dev/null http://127.0.0.1:8000/
curl -sS -D - -o /dev/null http://127.0.0.1:8000/account
```

Write down the status and any redirect destination. Check whether the app responds differently when a user navigates from a signed-in browser tab.

## 2. Follow the session in DevTools

In the Network panel, preserve the log, sign in to your test account, visit the account page and sign out. Track where a session is set and cleared. Check the cookie attributes under the fixture's intended protocol and observe the account response after sign-out. Redact session values in screenshots.

## 3. Document the browser boundary

Use the [web authorization reference](../web/access-decisions.md) to describe what a signed-out visitor should be able to see. Write the requested URL, precondition, expected status and actual behavior in a [retest record](../reporting/retest.md).

## Course reference

[OffSec WEB-200](https://www.offsec.com/courses/web-200/). Independent study map reviewed 2026-12-11.
