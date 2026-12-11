---
title: "OSCP study map"
description: "PEN-200 | Host fundamentals and evidence collection"
related:
  - "network/traffic-policy"
  - "windows/service-identity"
  - "reporting/retest"
---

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

## Course reference

[OffSec PEN-200](https://www.offsec.com/courses/pen-200/). Independent study map reviewed 2026-12-11.
