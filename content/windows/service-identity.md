---
title: "Windows internals"
description: "Explain which identity a Windows service uses to access a resource."
class: defensive
type: overview
status: "unverified"
platform:
  - "Windows"
domain: "windows"
difficulty: "foundational"
certifications:
  - "CRTP"
  - "OSEP"
  - "CRTE"
references:
  - ms-service-user-accounts
---

## Review

Separate the service account, its token and the access control list on the resource. A service running successfully establishes that it can start. It says little about which files or network shares its account can read.

## Evidence to collect

Using a sample service inventory and an exported ACL, identify the service account and the group that grants it access. Propose a narrower grant and name a business operation to exercise after the change.
