---
title: "OSEP study map"
description: "PEN-300 | Enterprise Windows trust and telemetry"
related:
  - "windows/service-identity"
  - "detection/account-changes"
  - "exercises/scope"
---

## Prerequisites

Be comfortable reading Windows service identities and directory group membership. Use Windows PowerShell and a Windows VM with administrator-provided sample logs and a documented service baseline.

## 1. Trace a service identity

Pick one application in the [service identity inventory exercise](../windows/service-identity.md). On the Windows VM, compare its configured account and current state against the approved baseline.

```powershell
Get-CimInstance Win32_Service -Filter "Name = 'Spooler'" |
    Select-Object Name, StartName, State
```

Write down which team owns the account, which systems trust it, and where an administrator can verify its effective access. A running service alone tells you little about those boundaries.

## 2. Correlate policy and telemetry

Use an exported PowerShell Operational log from your lab. Event 4104 represents script block logging when that feature is configured. Inspect the timeline before interpreting a gap.

```powershell
Get-WinEvent -FilterHashtable @{
    Path = 'C:\Lab\PowerShell-Operational.evtx'
    Id = 4104
} -MaxEvents 10 | Select-Object TimeCreated, Id, MachineName
```

Separately apply the [account-change review](../detection/account-changes.md) to a synthetic directory event. Correlate timestamps, identities and change tickets. Record whether missing telemetry stems from collection, policy, or the fixture itself.

## 3. Run a controlled tabletop

Use the [exercise scoping guide](../exercises/scope.md) for a scenario where a service account appears in an unexpected group. Assign an observer to track when responders identify the account owner, locate evidence and decide how to contain the change.

## Course reference

[OffSec PEN-300](https://www.offsec.com/courses/pen-300/). Independent study map reviewed 2026-12-11.
