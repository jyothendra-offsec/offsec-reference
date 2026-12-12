---
title: "Access control review"
description: "Review authorization at the point where a record is read or changed, distinct from the web application security topic list."
class: defensive
type: overview
status: "unverified"
platform:
  - "Web"
domain: "web"
difficulty: "foundational"
certifications:
  - "OSWA"
  - "OSWE"
  - "OSCP"
references:
  - owasp-cs-authz
tools:
  - Browser developer tools
---

## Review

Compare the route handler for reading an invoice with the handler that exports it. Trace both to the same account and tenant check. A hidden button only changes what the browser displays.

## Evidence to collect

Create two synthetic tenants in the application test suite. Assert that the export handler returns no invoice data for a user assigned only to the other tenant. Capture the assertion, application revision and response status.
