---
title: DLL hijacking
description: Find a privileged process that loads a missing DLL from a writable or earlier-searched directory, and plant a matching payload DLL.
status: unverified
origin: privilege-escalation/windows-privesc.md §9, §12
related:
  - windows-privilege-escalation/services
sources:
  - lolbas
---

```cmd
# Writable dir in PATH or next to a privileged exe that loads a missing DLL.
echo %PATH%
# Use Process Monitor (procmon) → filter Result=NAME NOT FOUND, Path ends .dll
# Drop a malicious DLL with a matching name in a writable, earlier-searched dir.
```

## Worked flow

```text
1. Run Procmon, filter: Result is "NAME NOT FOUND" AND Path ends with ".dll"
2. Find a privileged process loading a missing DLL from a writable/earlier dir.
3. Build a payload DLL (msfvenom -p windows/x64/exec ... -f dll) named to match.
4. Drop it, restart the process/service.  (LOLBAS has known-hijackable binaries.)
```
