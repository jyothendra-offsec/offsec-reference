---
title: "Account changes and MITRE ATT&CK T1098"
description: "Investigate an unexpected privilege grant and distinguish routine administration from unexplained access."
class: defensive
type: overview
status: "unverified"
platform:
  - "Windows"
domain: "detection"
difficulty: "foundational"
certifications:
  - "CRTP"
  - "Security+"
  - "Zero-Point Security"
attack:
  - "T1098"
tools:
  - "Event Viewer"
references:
  - attack-t1098
---

## Review

MITRE names T1098 Account Manipulation and maps it to Persistence and Privilege Escalation. For a Windows directory group change, correlate the actor, target account, group, time and originating system with an approved change record. A matching ticket should describe the same account and intended access.

## Evidence to collect

Review a synthetic group-change record in Event Viewer. Compare its fields with a sample ticket. If the change has no owner, preserve the event, investigate the actor and have the directory owner review effective group membership. Limit standing rights to change privileged groups.

See the [ATT&CK detection and mitigation map](attack-defense.md) for related identity and endpoint evidence.
