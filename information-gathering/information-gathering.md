# Information Gathering / Reconnaissance

The phase before everything else. Map the attack surface, then let what you find
drive scanning → enumeration → exploitation. Authorized scope only — passive
first, then active, and respect the Rules of Engagement on what you may touch.

Placeholders: `TARGET`, `TARGET_IP`, `DOMAIN` (example.com), `CIDR`
(10.10.10.0/24), `ATTACKER_IP`.

---

## 1. Passive OSINT (no packets to the target)

```bash
# WHOIS / ownership / ASN
whois DOMAIN
whois TARGET_IP
amass intel -org "Target Company"              # org -> ASN/domains
curl -s "https://api.bgpview.io/asn/ASN/prefixes"

# DNS history / passive DNS
curl -s "https://crt.sh/?q=%25.DOMAIN&output=json" | jq -r '.[].name_value' | sort -u   # cert transparency = subdomains
dnsrecon -d DOMAIN
# Passive subdomain sources
subfinder -d DOMAIN -all -silent
amass enum -passive -d DOMAIN
assetfinder --subs-only DOMAIN
findomain -t DOMAIN

# Search-engine recon / Google dorking (run in browser or SearXNG)
#   site:DOMAIN -www           filetype:pdf site:DOMAIN
#   site:DOMAIN inurl:admin     intitle:"index of" site:DOMAIN
#   site:pastebin.com DOMAIN    site:github.com DOMAIN password

# Emails, names, hosts
theHarvester -d DOMAIN -b all
theHarvester -d DOMAIN -b bing,crtsh,duckduckgo,hackertarget

# Leaked creds / breaches (your own lab/authorized use)
#   haveibeenpwned (manual), dehashed (API), breach-parse against your wordlists

# Code / secret leaks
#   github-dorks, trufflehog, gitleaks against public repos in scope
trufflehog github --org=target-org
gitleaks detect --source . -v

# Shodan / Censys (passive external footprint)
shodan host TARGET_IP
shodan search "org:\"Target Company\""
shodan search "ssl.cert.subject.cn:DOMAIN"

# Metadata from public docs
exiftool downloaded_file.pdf
# metagoofil / FOCA to harvest usernames, software versions, paths
```

## 2. DNS enumeration

```bash
# Records
dig DOMAIN ANY +noall +answer
dig A DOMAIN; dig MX DOMAIN; dig NS DOMAIN; dig TXT DOMAIN
host -t ns DOMAIN; host -t mx DOMAIN
nslookup -type=any DOMAIN

# Zone transfer (often misconfigured)
dig axfr DOMAIN @ns1.DOMAIN
dnsrecon -d DOMAIN -t axfr
fierce --domain DOMAIN

# Subdomain brute force (active)
dnsrecon -d DOMAIN -D /usr/share/seclists/Discovery/DNS/subdomains-top1million-110000.txt -t brt
gobuster dns -d DOMAIN -w /usr/share/seclists/Discovery/DNS/subdomains-top1million-110000.txt
ffuf -w wordlist.txt -u http://DOMAIN -H "Host: FUZZ.DOMAIN"        # vhost fuzz
puredns bruteforce wordlist.txt DOMAIN -r resolvers.txt

# Reverse DNS over a range
for ip in $(seq 1 254); do host 10.10.10.$ip; done | grep -v "not found"
dnsrecon -r CIDR
```

## 3. Host discovery (which hosts are alive)

```bash
nmap -sn CIDR -oA sweep                         # ping sweep (no port scan)
nmap -sn -PE -PP -PS21,22,80,443,3389 CIDR      # mixed probes if ICMP filtered
fping -a -g CIDR 2>/dev/null                     # fast alive list
arp-scan --localnet                              # L2, same subnet (most reliable)
netdiscover -r CIDR
masscan CIDR -p80,443,445 --rate 1000 --open     # quick alive-by-port
```

## 4. Port scanning

```bash
# Fast all-ports then targeted service scan (classic 2-step)
rustscan -a TARGET_IP --ulimit 5000 -- -sV -sC         # fast port find -> nmap
nmap -p- --min-rate 5000 -T4 TARGET_IP -oA allports     # all TCP ports
ports=$(grep -oP '^\d+(?=/tcp\s+open)' allports.nmap | paste -sd,)
nmap -p$ports -sV -sC -O -oA deep TARGET_IP             # versions + default scripts + OS

# UDP (slow — top ports only)
nmap -sU --top-ports 100 -T4 TARGET_IP -oA udp
nmap -sU -p53,67,69,123,161,500 TARGET_IP

# Full aggressive one-liner
nmap -A -p- -T4 TARGET_IP -oA full

# Mass scanning a range
masscan CIDR -p1-65535 --rate 10000 -oL masscan.txt
```

## 5. Per-service enumeration

### FTP (21)
```bash
nmap -p21 -sV --script=ftp-anon,ftp-syst TARGET_IP
ftp TARGET_IP                 # try anonymous / anonymous
wget -r ftp://anonymous:anonymous@TARGET_IP/
```

### SSH (22)
```bash
nmap -p22 --script=ssh2-enum-algos,ssh-auth-methods TARGET_IP
ssh-audit TARGET_IP
ssh USER@TARGET_IP            # banner, auth methods
```

### SMTP (25/465/587)
```bash
nmap -p25 --script=smtp-commands,smtp-enum-users,smtp-open-relay TARGET_IP
smtp-user-enum -M VRFY -U users.txt -t TARGET_IP
nc -nv TARGET_IP 25           # VRFY root / EXPN / RCPT TO
```

### DNS (53)  — see section 2.

### HTTP/HTTPS (80/443/8080/8443)
```bash
whatweb -a3 http://TARGET_IP
nmap -p80,443 --script=http-enum,http-title,http-headers,http-methods TARGET_IP
curl -sI http://TARGET_IP                 # headers / server
curl -s http://TARGET_IP/robots.txt
# TLS cert often leaks hostnames/subdomains
openssl s_client -connect TARGET_IP:443 </dev/null 2>/dev/null | openssl x509 -noout -text | grep -A1 "Subject Alternative"
# full web enum -> section 6
```

### POP3/IMAP (110/143/993/995)
```bash
nmap -p110,143,993,995 --script=pop3-capabilities,imap-capabilities TARGET_IP
```

### SMB / NetBIOS / RPC (135/139/445)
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

### SNMP (161/udp)
```bash
nmap -sU -p161 --script=snmp-info,snmp-interfaces,snmp-processes TARGET_IP
onesixtyone -c /usr/share/seclists/Discovery/SNMP/common-snmp-community-strings.txt TARGET_IP
snmpwalk -v2c -c public TARGET_IP
snmpwalk -v2c -c public TARGET_IP 1.3.6.1.4.1.77.1.2.25   # users
snmpbulkwalk -v2c -c public TARGET_IP
```

### LDAP (389/636/3268)
```bash
nmap -p389 --script="ldap-rootdse,ldap-search" TARGET_IP
ldapsearch -x -H ldap://TARGET_IP -s base namingcontexts      # base DN
ldapsearch -x -H ldap://TARGET_IP -b "DC=example,DC=com"
nxc ldap TARGET_IP -u '' -p '' --users
windapsearch -d DOMAIN --dc-ip TARGET_IP -U
```

### Kerberos (88)  — external AD user enumeration
```bash
kerbrute userenum -d DOMAIN --dc TARGET_IP /usr/share/seclists/Usernames/xato-net-10-million-usernames.txt
nmap -p88 --script=krb5-enum-users --script-args krb5-enum-users.realm='DOMAIN' TARGET_IP
```

### MSSQL (1433)
```bash
nmap -p1433 --script="ms-sql-info,ms-sql-ntlm-info,ms-sql-empty-password" TARGET_IP
nxc mssql TARGET_IP -u USER -p PASS
impacket-mssqlclient USER:PASS@TARGET_IP
```

### MySQL (3306) / PostgreSQL (5432)
```bash
nmap -p3306 --script=mysql-info,mysql-empty-password,mysql-users TARGET_IP
mysql -h TARGET_IP -u root -p
nmap -p5432 --script=pgsql-brute TARGET_IP
psql -h TARGET_IP -U postgres
```

### RDP (3389)
```bash
nmap -p3389 --script="rdp-ntlm-info,rdp-enum-encryption" TARGET_IP
nxc rdp TARGET_IP -u USER -p PASS
xfreerdp /v:TARGET_IP /u:USER /p:PASS
```

### WinRM (5985/5986)
```bash
nmap -p5985,5986 --script=http-title TARGET_IP
nxc winrm TARGET_IP -u USER -p PASS
evil-winrm -i TARGET_IP -u USER -p PASS
```

### NFS (111/2049)
```bash
nmap -p111,2049 --script="nfs-ls,nfs-showmount,rpcinfo" TARGET_IP
showmount -e TARGET_IP
mount -t nfs TARGET_IP:/share /mnt
```

### Redis (6379) / Mongo (27017) / Memcached (11211)
```bash
nmap -p6379 --script=redis-info TARGET_IP
redis-cli -h TARGET_IP
nmap -p27017 --script=mongodb-info TARGET_IP
mongo --host TARGET_IP
```

## 6. Web application enumeration

```bash
# Fingerprint
whatweb -a3 http://TARGET_IP ; wappalyzer
nmap --script=http-enum -p80,443 TARGET_IP

# Directory / file brute force
gobuster dir -u http://TARGET_IP -w /usr/share/seclists/Discovery/Web-Content/raft-medium-directories.txt -x php,txt,html,bak -t 50
feroxbuster -u http://TARGET_IP -w /usr/share/seclists/Discovery/Web-Content/raft-medium-words.txt -x php,txt
ffuf -u http://TARGET_IP/FUZZ -w wordlist.txt -mc 200,204,301,302,307,401,403 -recursion

# Virtual hosts
ffuf -u http://TARGET_IP -H "Host: FUZZ.DOMAIN" -w subdomains.txt -fs <baseline_size>
gobuster vhost -u http://DOMAIN -w subdomains.txt

# Params / API
ffuf -u "http://TARGET_IP/page?FUZZ=1" -w params.txt -fs <size>
arjun -u http://TARGET_IP/api/endpoint

# Scanners
nikto -h http://TARGET_IP
nuclei -u http://TARGET_IP -severity low,medium,high,critical
wpscan --url http://TARGET_IP --enumerate u,vp,vt --api-token TOKEN     # WordPress
joomscan -u http://TARGET_IP ; droopescan scan drupal -u http://TARGET_IP

# Subdomain takeover check
subzy run --targets subs.txt ; nuclei -l subs.txt -t takeovers/
```

## 7. Vulnerability analysis (map findings to exploits)

```bash
nmap --script vuln -p<ports> TARGET_IP               # built-in vuln scripts
nuclei -l targets.txt -severity critical,high
searchsploit "Apache 2.4.49"                          # offline exploit-db
searchsploit -m 50383                                 # copy exploit locally
# Match versions found in section 5 to CVEs; verify before firing.
```

## 8. Automated all-in-one recon frameworks

```bash
# nmapAutomator / AutoRecon drive the above end-to-end
autorecon TARGET_IP
nmapAutomator.sh -H TARGET_IP -t All
# reconftw for external domain recon
reconftw -d DOMAIN -r
```

---
### Recon → next step
- Open web port → `information-gathering` §6, then test the app.
- 445/139/389/88 open → it's AD: `../privilege-escalation/active-directory-privesc.md` §1–2.
- Got a shell → `../post-exploitation/post-exploitation.md` + local privesc files.
- Internal subnet behind the host → `../tunneling/tunneling-pivoting.md`.

---

## 10. Extended external surface

### Cloud & storage asset discovery
```bash
cloud_enum -k DOMAIN -k companyname                # S3/GCS/Azure buckets & blobs
# S3
aws s3 ls s3://BUCKET --no-sign-request ; curl -s https://BUCKET.s3.amazonaws.com/
# Azure blob / GCP bucket brute via wordlists (e.g. with cloud_enum / s3scanner)
s3scanner scan --bucket BUCKET
```

### JS / endpoint / historical URL mining
```bash
katana -u https://TARGET -jc -silent              # crawl + JS endpoints
getallurls (gau) DOMAIN ; waybackurls DOMAIN      # archived URLs
subjs -i live.txt | grep -i DOMAIN                # find JS files
# extract endpoints/secrets from JS
cat app.js | grep -oE '"/[a-zA-Z0-9_/\.-]+"' | sort -u
```

### API / GraphQL
```bash
# GraphQL introspection
curl -s https://TARGET/graphql -H 'Content-Type: application/json' \
  -d '{"query":"{__schema{types{name fields{name}}}}"}' | jq .
# Swagger / OpenAPI
curl -s https://TARGET/swagger.json ; curl -s https://TARGET/openapi.json
arjun -u https://TARGET/api/x                      # param discovery
```

### WAF / tech / screenshots
```bash
wafw00f https://TARGET
gowitness scan file -f live.txt                    # or aquatone / eyewitness
httpx -l hosts.txt -title -tech-detect -status-code -o live.txt
```
