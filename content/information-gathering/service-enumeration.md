---
title: Per-service enumeration
description: "Enumeration commands grouped by service and default port: FTP, SSH, SMTP, DNS, HTTP, POP3/IMAP, SMB/RPC, SNMP, LDAP, Kerberos, MSSQL, MySQL/PostgreSQL, RDP, WinRM, NFS, Redis and MongoDB."
status: needs-review
origin: information-gathering/information-gathering.md §5
related:
  - information-gathering/network-scanning
  - information-gathering/web-enumeration
  - active-directory/enumeration
---

## FTP (21)
```bash
nmap -p21 -sV --script=ftp-anon,ftp-syst TARGET_IP
ftp TARGET_IP                 # try anonymous / anonymous
wget -r ftp://anonymous:anonymous@TARGET_IP/
```

## SSH (22)
```bash
nmap -p22 --script=ssh2-enum-algos,ssh-auth-methods TARGET_IP
ssh-audit TARGET_IP
ssh USER@TARGET_IP            # banner, auth methods
```

## SMTP (25/465/587)
```bash
nmap -p25 --script=smtp-commands,smtp-enum-users,smtp-open-relay TARGET_IP
smtp-user-enum -M VRFY -U users.txt -t TARGET_IP
nc -nv TARGET_IP 25           # VRFY root / EXPN / RCPT TO
```

## DNS (53)

See [DNS enumeration](dns-enumeration.md).

## HTTP/HTTPS (80/443/8080/8443)
```bash
whatweb -a3 http://TARGET_IP
nmap -p80,443 --script=http-enum,http-title,http-headers,http-methods TARGET_IP
curl -sI http://TARGET_IP                 # headers / server
curl -s http://TARGET_IP/robots.txt
# TLS cert often leaks hostnames/subdomains
openssl s_client -connect TARGET_IP:443 </dev/null 2>/dev/null | openssl x509 -noout -text | grep -A1 "Subject Alternative"
# full web enum -> see Web application enumeration
```

Full web enumeration: [Web application enumeration](web-enumeration.md).

## POP3/IMAP (110/143/993/995)
```bash
nmap -p110,143,993,995 --script=pop3-capabilities,imap-capabilities TARGET_IP
```

## SMB / NetBIOS / RPC (135/139/445)
```bash
nmap -p139,445 --script="smb-os-discovery,smb-enum-shares,smb-enum-users,smb-protocols,smb-security-mode,smb2-security-mode" TARGET_IP
nxc smb TARGET_IP                         # OS, domain, signing, SMBv1
nxc smb TARGET_IP -u '' -p '' --shares --users --rid-brute
nxc smb TARGET_IP -u 'guest' -p '' --shares
smbclient -L //TARGET_IP -N               # list shares (null)
smbclient //TARGET_IP/SHARE -N
smbmap -H TARGET_IP -u '' -p ''           # share perms
enum4linux-ng -A TARGET_IP
rpcclient -U "" -N TARGET_IP              # enumdomusers, querydominfo, lsaenumsid
```

## SNMP (161/udp)
```bash
nmap -sU -p161 --script=snmp-info,snmp-interfaces,snmp-processes TARGET_IP
onesixtyone -c /usr/share/seclists/Discovery/SNMP/common-snmp-community-strings.txt TARGET_IP
snmpwalk -v2c -c public TARGET_IP
snmpwalk -v2c -c public TARGET_IP 1.3.6.1.4.1.77.1.2.25   # users
snmpbulkwalk -v2c -c public TARGET_IP
```

## LDAP (389/636/3268)
```bash
nmap -p389 --script="ldap-rootdse,ldap-search" TARGET_IP
ldapsearch -x -H ldap://TARGET_IP -s base namingcontexts      # base DN
ldapsearch -x -H ldap://TARGET_IP -b "DC=example,DC=com"
nxc ldap TARGET_IP -u '' -p '' --users
windapsearch -d DOMAIN --dc-ip TARGET_IP -U
```

## Kerberos (88) — external AD user enumeration
```bash
kerbrute userenum -d DOMAIN --dc TARGET_IP /usr/share/seclists/Usernames/xato-net-10-million-usernames.txt
nmap -p88 --script=krb5-enum-users --script-args krb5-enum-users.realm='DOMAIN' TARGET_IP
```

## MSSQL (1433)
```bash
nmap -p1433 --script="ms-sql-info,ms-sql-ntlm-info,ms-sql-empty-password" TARGET_IP
nxc mssql TARGET_IP -u USER -p PASS
impacket-mssqlclient USER:PASS@TARGET_IP
```

## MySQL (3306) / PostgreSQL (5432)
```bash
nmap -p3306 --script=mysql-info,mysql-empty-password,mysql-users TARGET_IP
mysql -h TARGET_IP -u root -p
nmap -p5432 --script=pgsql-brute TARGET_IP
psql -h TARGET_IP -U postgres
```

## RDP (3389)
```bash
nmap -p3389 --script="rdp-ntlm-info,rdp-enum-encryption" TARGET_IP
nxc rdp TARGET_IP -u USER -p PASS
xfreerdp /v:TARGET_IP /u:USER /p:PASS
```

## WinRM (5985/5986)
```bash
nmap -p5985,5986 --script=http-title TARGET_IP
nxc winrm TARGET_IP -u USER -p PASS
evil-winrm -i TARGET_IP -u USER -p PASS
```

## NFS (111/2049)
```bash
nmap -p111,2049 --script="nfs-ls,nfs-showmount,rpcinfo" TARGET_IP
showmount -e TARGET_IP
mount -t nfs TARGET_IP:/share /mnt
```

## Redis (6379) / Mongo (27017) / Memcached (11211)
```bash
nmap -p6379 --script=redis-info TARGET_IP
redis-cli -h TARGET_IP
nmap -p27017 --script=mongodb-info TARGET_IP
mongo --host TARGET_IP
```

> [!WARNING]
> **Needs review:** the legacy `mongo` shell was deprecated and then removed in MongoDB 6.0
> in favour of `mongosh`. On current systems use `mongosh --host TARGET_IP`.

> [!NOTE]
> This section lists no Memcached (11211) command yet.
