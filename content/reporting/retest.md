---
title: "Reporting and remediation"
description: "Write a finding that a system owner can fix and a second reviewer can close."
class: defensive
type: overview
status: "unverified"
platform:
  - "Cross-platform"
domain: "reporting"
difficulty: "foundational"
certifications:
  - "OSCP"
  - "OSWE"
  - "Security+"
  - "HTB"
references:
  - nist-800-115
---

## Review

Record the affected asset and build, the expected control, and the observed result. Give each evidence item a timestamp and redact customer identifiers. Describe impact in terms of the data or operation affected.

## Evidence to collect

For a fictional invoice export, assign the authorization fix to the API owner. Close the finding when a user in tenant A can export their own invoice and is denied an invoice in tenant B. Attach both test outcomes and the deployed revision.
