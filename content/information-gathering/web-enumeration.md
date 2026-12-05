---
title: Web application enumeration
description: Fingerprinting, directory and file brute forcing, virtual hosts, parameter discovery, scanners, and subdomain-takeover checks.
status: unverified
origin: information-gathering/information-gathering.md §6
related:
  - information-gathering/service-enumeration
  - information-gathering/external-surface
---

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
