---
title: "ATT&CK detection and mitigation"
description: "Relate identity, scripting, service changes and remote access to telemetry and control checks."
class: defensive
type: overview
attack:
  - T1059
  - T1078
  - T1543.003
  - T1021
related:
  - detection/account-changes
  - windows/service-identity
  - network/traffic-policy
  - reporting/retest
---

## Identity and remote access

| Technique | Defensive evidence | Control to verify |
| --- | --- | --- |
| [T1078 Valid Accounts](https://attack.mitre.org/techniques/T1078/) | Compare authentication records against expected account owners, source devices, and sign-in patterns. Account success alone does not establish identity or intent. | Confirm multifactor coverage for interactive accounts and review standing access for service accounts. |
| [T1021 Remote Services](https://attack.mitre.org/techniques/T1021/) | Compare remote logons with network telemetry and the approved administration path. Distinguish routine support from a connection that crosses a restricted boundary. | Limit remote administration to approved source networks and management hosts. Review exceptions against the [traffic policy](../network/traffic-policy.md). |
| [T1098 Account Manipulation](https://attack.mitre.org/techniques/T1098/) | Compare the actor, group, affected account, and timestamp to the change record. | Review [group and account changes](account-changes.md) and limit standing rights to administer privileged groups. |

## Endpoint activity

| Technique | Defensive evidence | Control to verify |
| --- | --- | --- |
| [T1059 Command and Scripting Interpreter](https://attack.mitre.org/techniques/T1059/) | Review interpreter process creation, parent process and user context. Where available, corroborate with script telemetry and an approved maintenance record. | Check interpreter and script logging coverage and review allowed administrative tooling. |
| [T1543.003 Windows Service](https://attack.mitre.org/techniques/T1543/003/) | Compare a service installation or configuration change against the known service owner, binary inventory and maintenance window. | Restrict service configuration privileges and review [service identities](../windows/service-identity.md). |

## Inspect exported Windows logs

Use PowerShell against Windows Event Log exports from a lab. Event 4624 records a successful logon. The event fields provide the logon type and other context needed before assessing remote access. Event 7045 reports a service installation in the System log. Test whether expected administrative events appear in the exports before drawing conclusions from their absence.

```powershell
Get-WinEvent -FilterHashtable @{Path = '.\Security.evtx'; Id = 4624} -MaxEvents 20 |
    Select-Object TimeCreated, Id, MachineName

Get-WinEvent -FilterHashtable @{Path = '.\System.evtx'; Id = 7045} -MaxEvents 20 |
    Select-Object TimeCreated, Id, MachineName
```

Capture the fixture, event fields, analyst conclusion, and evidence gap in a [retest record](../reporting/retest.md). A single event is a lead. Use independent evidence to establish the account, origin, action, and timing.
