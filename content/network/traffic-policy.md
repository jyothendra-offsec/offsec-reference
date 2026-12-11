---
title: "Network security"
description: "Reconcile a firewall rule with its owner, purpose and observed use."
status: "unverified"
platform:
  - "Network"
domain: "network"
difficulty: "foundational"
certifications:
  - "OSCP"
  - "Security+"
  - "HTB"
  - "TryHackMe"
sources:
  - traffic-policy-reference
---

## Review

Pick one permitted service between two zones. Record the intended source group, destination, protocol, owner and expiry. Compare the approved request with the effective policy, including earlier rules that can match first.

## Evidence to collect

Use an exported rule set and redacted traffic logs. Document one expected flow and one flow the policy should deny. An empty log interval can also mean missing telemetry.
