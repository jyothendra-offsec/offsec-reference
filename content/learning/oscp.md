---
title: "OSCP study map"
description: "PEN-200 | Host fundamentals and evidence collection"
class: administration
type: overview
related:
  - "network/traffic-policy"
  - "windows/service-identity"
  - "reporting/retest"
---

## Quick reference

| Task | What to record |
| --- | --- |
| Compare DNS answers | Resolver, name, record type and expected zone entry. |
| Verify a local service | Bind address, port, service owner and the configuration revision. |
| Inspect a file boundary | Account, group, path and permission bits. |
| Retest a finding | Host context, expected result, observed result and evidence timestamp. |

## Prerequisites

Know how to read a subnet, navigate a Linux shell, and distinguish a Windows user from a service account. Use a Linux VM with a local web service and a Windows VM with a sample service inventory.

## 1. Explain a listening service

From the Linux VM console, connect an address and port to the expected service. Linux loopback addresses are reachable from that VM only. Compare the output against the [network policy reference](../network/traffic-policy.md).

```bash
ip -brief address
ss -lnt
systemctl status nginx --no-pager
```

Record the bind address, port, expected owner, and the state reported by the service manager. A listening socket and a healthy application are separate observations.

## 2. Read an identity and file boundary

Run these commands on your Linux VM. Predict whether the current user can read the file and name the owner, group, and mode that explain your answer.

```bash
id
stat -c '%A %a %U:%G %n' /etc/hosts
```

Repeat the reasoning with a sample Windows service and its resource permissions using the [Windows service identity reference](../windows/service-identity.md).

## 3. Produce a retest record

In your own fixture, change the intended bind address to loopback, reload the service, and capture the new socket listing. Write down the expected behavior, the observed change, and where you ran the command. Use the [reporting and retest guide](../reporting/retest.md) to make the evidence reproducible.


## From the OSCP notes

The DNS section in *OSCP Notes by Jyothendra* (pp. 1–2) introduces name and TXT records. Recreate that comparison using a resolver you administer and a preconfigured lab record. Replace the loopback address if your lab resolver runs on a different approved host.

```bash
dig @127.0.0.1 lab.test A +noall +answer
dig @127.0.0.1 lab.test TXT +noall +answer
```

Record the queried name, answer type, and resolver. Compare the results with the zone configuration. A missing answer is a prompt to check the record type, name and resolver configuration.

### Organize evidence for retest

The reporting notes (p. 268) distinguish an executive summary, scope, supporting evidence, and remediation. Write each finding so a second student can associate the observation with a fixture, expected behavior and proposed fix. Capture host context before collecting screenshots or outputs.

```bash
date -u +%FT%TZ
hostname
id -un
ip -brief address
```

The evidence checklist (p. 322) emphasizes machine identity and repeatable records. Keep raw evidence private and redact credentials, lab flags and personal data from anything shared. Use the [retest guide](../reporting/retest.md) to state what outcome would close the finding.

## Course reference

[OffSec PEN-200](https://www.offsec.com/courses/pen-200/). Independent study map reviewed 2026-12-11.
