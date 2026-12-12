---
title: "OSEP study map"
description: "PEN-300 | Enterprise Windows trust and telemetry"
class: administration
type: overview
related:
  - "windows/service-identity"
  - "detection/account-changes"
  - "exercises/scope"
  - "detection/account-changes"
---

## Quick reference

| Review task | What to correlate |
| --- | --- |
| Identify a Windows service | Configured identity, service owner and approved baseline. |
| Review script telemetry | Host, event timestamp, interpreter ancestry and logging coverage. |
| Review local group changes | Actor, affected account or group and change record. |
| Preserve investigation evidence | Original export, analysis copy, collection details and gaps. |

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


## From the OSEP notes

The defensive review in *OSEP Notes by Jyothendra* (p. 1) emphasizes process ancestry, outbound activity, administrative group changes, and evidence preservation. Review two synthetic records side by side. Give one a documented administrative purpose and leave one unexplained. Record what independent evidence would distinguish them before assigning confidence.

| Observation | Evidence to examine |
| --- | --- |
| An Office process is associated with interpreter activity | Process creation time, ancestor process, signed binary identity and the applicable workstation policy. |
| An unexpected outbound connection appears | Source process, destination, timestamp and the approved communication requirements for that workload. |
| A privileged local group changes | Actor, account added or removed, affected host and matching change ticket. |
| A web worker starts an unusual child process | Application request timing, worker identity, process creation and the deployment baseline. |

### Review a synthetic local-group change

Read an exported Security log from a Windows lab with Security Group Management auditing enabled. Events 4732 and 4733 represent additions and removals in security-enabled local groups. Inspect the named group and match the actor and member to the change record before deciding whether the event concerns local administrators.

```powershell
Get-WinEvent -FilterHashtable @{
    Path = '.\Security.evtx'
    Id = 4732, 4733
} -MaxEvents 20 | Select-Object TimeCreated, Id, MachineName, Message
```

Record the host, timeline, and any telemetry gaps. Preserve the original export and use a copy for analysis. Follow the lab's snapshot and cleanup procedure after preserving evidence. Compare the result with the [account-change review](../detection/account-changes.md).

## Course reference

[OffSec PEN-300](https://www.offsec.com/courses/pen-300/). Independent study map reviewed 2026-12-11.
