---
title: NTLM, Net-NTLM capture, relay and pass-the-hash
description: How NTLM challenge-response authentication works, why the NT hash is password-equivalent, how Net-NTLMv2 responses are captured by name-resolution poisoning and cracked or relayed, what pass-the-hash is — with the source notes' corrections, read-only configuration checks and the signing, LLMNR and NTLM-restriction controls that close each path.
class: sensitive
status: unverified
related:
  - credentials/index
  - credentials/kerberos
  - credentials/windows-credential-stores
  - credentials/password-cracking
  - active-directory/pass-the-hash
  - active-directory/delegation-and-coercion
  - active-directory/lateral-movement
references:
  - ms-ntlm
  - ms-nlmp
  - attack-t1557-001
  - attack-t1187
  - attack-t1550-002
  - attack-t1110-002
  - ms-smb-signing
  - ms-smb-signing-control
  - ms-smb-hardening
  - msrc-ntlm-relay-2024
  - ms-ldap-signing
  - ms-lan-manager-auth-level
  - ms-restrict-ntlm
  - ms-ntlm-audit
  - cisa-llmnr
  - ms-uac-remote-restrictions
  - ms-protected-users
  - ms-laps
  - ms-event-4624
  - ms-event-4776
  - nmap-smb2-security-mode
---

## Overview

NTLM is Windows' older challenge-response authentication protocol. Kerberos
replaced it as the preferred protocol in domains, but NTLM is still used for
access by IP address, for local accounts, for workgroup systems and as a
fallback whenever Kerberos fails. Three weaknesses make it central to Windows
attacks: the NT hash is all a client needs to authenticate (pass-the-hash),
the challenge-response exchange can be captured and cracked offline, and it
can be forwarded to another server in real time (relay). The source notes
cover dumping and cracking NT hashes, capturing Net-NTLMv2 responses with
Responder, relaying them with ntlmrelayx, and passing the hash with Impacket
and xfreerdp.

## Purpose

- Understand the NTLM exchange well enough to tell an NT hash from a
  Net-NTLMv2 response and know what each can be used for.
- Recognise the conditions each attack needs, so that configuration
  reviews can check exactly those conditions.
- Know the events that distinguish these attacks from normal NTLM traffic.

## Technical explanation

### How NTLM works

1. **Negotiate**: the client offers NTLM to the server.
2. **Challenge**: the server answers with a random 8-byte challenge.
3. **Authenticate**: the client computes a response from the challenge and
   the user's NT hash and sends it with the user and domain names.
4. The server checks the response itself (local accounts) or passes it to a
   domain controller (domain accounts), which recomputes it from the stored
   NT hash. On the domain controller this is event 4776.

The password never crosses the network, but the **NT hash** (MD4 of the
UTF-16LE password, unsalted) is the only secret the client uses. Anyone who
holds the hash can compute valid responses without ever knowing the
password. The NTLMv2 response mixes in a client challenge, a timestamp and
target information; the older NTLMv1 and LM responses are much weaker and
should be refused everywhere.

### NT hashes

NT hashes of local accounts sit in the SAM database; those of logged-on users
are in LSASS memory; a domain's are in `NTDS.dit` on every domain controller.
The notes read local hashes with Mimikatz (`privilege::debug`,
`token::elevate`, `lsadump::sam`) and crack them with hashcat mode 1000 and the
`best64` rule (see [Windows credential stores](windows-credential-stores.md)
and [Password cracking](password-cracking.md)). Because the hash is unsalted
and fast, weak and medium-length passwords fall quickly. One step in the OSEP
version (9.2.1) repeats `privilege::debug` where `token::elevate` and
`lsadump::sam` belong.

### Capturing and cracking Net-NTLMv2

When a Windows host cannot resolve a name through DNS, it falls back to
multicast and broadcast name resolution: LLMNR, NetBIOS Name Service (NBT-NS)
and mDNS. Any host on the segment can answer. Responder answers every such
query with its own address and runs SMB, HTTP and other servers that ask the
client to authenticate. The client then sends a Net-NTLMv2 response for the
logged-on user, which Responder prints in `user::domain:challenge:...` form.

The same capture works without poisoning whenever a host can be made to open
a path on the tester's server: a UNC path in a web application input, a
shortcut or document that loads a remote icon, or a coerced authentication
(see [Delegation and coercion](../active-directory/delegation-and-coercion.md)).
The notes trigger it with `dir \\<responder-host>\test` from a command shell
on the victim. The share does not need to exist; the authentication happens
before the path is checked. The notes describe this as an HTTP request, but a
UNC path uses SMB.

A Net-NTLMv2 response cannot be passed like a hash; it can only be cracked
(hashcat mode 5600) or relayed. Because each response includes the server
challenge, precomputed tables do not apply, and strong passwords survive.

### NTLM relay

Instead of cracking the response, a relay forwards the whole exchange to a
third server in real time and authenticates there as the victim. ntlmrelayx
listens for incoming authentication and replays it to the targets given with
`-t`; the notes use `--no-http-server -smb2support -c "<command>"` to run a
command on an SMB target. The relay only succeeds when:

- the target does not require SMB signing (or, for LDAP, signing and channel
  binding; for HTTP, Extended Protection for Authentication);
- the relayed account has the rights needed on the target, for example local
  administrator to run a command over SMB;
- the target is a different host from the victim; Windows blocks relaying a
  host's authentication back to itself.

Domain controllers have required SMB signing by default for years. Windows 11
24H2 requires signing for inbound and outbound SMB connections by default
(Home edition excepted), and Windows Server 2025 requires it for outbound
connections. Microsoft's December 2024 relay guidance adds further defaults:
Extended Protection for Authentication in Exchange Server 2019 CU14 and
later, and Extended Protection for AD CS and LDAP channel binding on Windows
Server 2025. Older member servers and workstations remain the usual relay
targets.

### Pass-the-hash

Pass-the-hash authenticates over NTLM with an NT hash instead of a password.
The notes use Impacket's `psexec`, `wmiexec` and `smbclient` with
`-hashes <LM>:<NT>` (the LM part may be empty), `xfreerdp /pth:<NT>` for RDP,
and Mimikatz `sekurlsa::pth`, which starts a process whose network logons use
the supplied hash. The OSCP notes label one of the two `impacket-psexec`
examples "smbclient" and spell `impacket-wmiexec` as "vmiexec".

Two conditions limit it:

- **Remote UAC**: for local accounts other than the built-in Administrator
  (RID 500), network logons get a filtered token, so administrative actions
  such as PsExec fail unless `LocalAccountTokenFilterPolicy` is set to 1.
  Domain accounts are not filtered.
- **RDP**: `/pth` only works when the server allows Restricted Admin mode,
  which is off by default (see
  [Security control bypass](../defense-evasion/security-control-bypass.md#rdp-restricted-admin-and-pass-the-hash)).

The NTLM hash spraying over WinRM in the OSEP notes (`netexec winrm -H
<hash-list>`) is pass-the-hash against many accounts at once. Shared local
administrator passwords make it devastating, which is the main reason for
LAPS. Pass-the-ticket and overpass-the-hash, the Kerberos equivalents, are on
[Kerberos](kerberos.md) and [Pass-the-hash](../active-directory/pass-the-hash.md).

## Relevant tools

| Tool | Use here |
|---|---|
| [Responder](tool:responder) | LLMNR, NBT-NS and mDNS poisoning and rogue authentication servers |
| [ntlmrelayx](tool:ntlmrelayx) | Relays captured NTLM authentication to SMB, LDAP, HTTP and MSSQL |
| [Impacket remote execution](tool:impacket-remote-execution) | `psexec`, `wmiexec` and others with `-hashes` |
| [Impacket](tool:impacket) | `smbclient` and the rest of the suite |
| [Mimikatz](tool:mimikatz) | `lsadump::sam`, `sekurlsa::pth` |
| [hashcat](tool:hashcat) | Modes 1000 (NT) and 5600 (Net-NTLMv2) |
| [xfreerdp](tool:xfreerdp) | RDP client with `/pth` for Restricted Admin mode |
| [NetExec](tool:netexec) | Hash checks over SMB and WinRM; lists hosts without SMB signing |
| [Nmap](tool:nmap) | `smb2-security-mode` script reports signing requirements |

## Safe technical references

Check whether a Windows server requires SMB signing:

```powershell class=administration
Get-SmbServerConfiguration | Select-Object RequireSecuritySignature, EnableSecuritySignature
```

Check signing on hosts in scope from the network; "enabled but not required"
means relay is possible:

```bash class=assessment
nmap -p 445 --script smb2-security-mode <host>
```

Check whether LLMNR is turned off by policy (`EnableMulticast` = 0) and how
NetBIOS over TCP/IP is set on each adapter (0 = from DHCP, 1 = on, 2 = off):

```powershell class=administration
Get-ItemProperty -Path 'HKLM:\SOFTWARE\Policies\Microsoft\Windows NT\DNSClient' -Name EnableMulticast -ErrorAction SilentlyContinue
```

```powershell class=administration
Get-CimInstance Win32_NetworkAdapterConfiguration -Filter "IPEnabled=True" | Select-Object Description, TcpipNetbiosOptions
```

Read the LAN Manager authentication level (5 = send NTLMv2 only, refuse LM
and NTLM) and whether remote UAC filtering has been turned off:

```powershell class=administration
Get-ItemProperty -Path HKLM:\SYSTEM\CurrentControlSet\Control\Lsa -Name LmCompatibilityLevel -ErrorAction SilentlyContinue
```

```powershell class=administration
Get-ItemProperty -Path HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System -Name LocalAccountTokenFilterPolicy -ErrorAction SilentlyContinue
```

List recent logons that used NTLM, to find what still depends on it:

```powershell class=defensive
Get-WinEvent -LogName Security -MaxEvents 200 -FilterXPath "*[System[EventID=4624] and EventData[Data[@Name='AuthenticationPackageName']='NTLM']]" |
  ForEach-Object { $d = @{}; ([xml]$_.ToXml()).Event.EventData.Data | ForEach-Object { $d[$_.Name] = $_.'#text' }; [pscustomobject]$d } |
  Select-Object TargetUserName, WorkstationName, IpAddress, LmPackageName, LogonType
```

## Important parameters

| Option | Tool | Meaning |
|---|---|---|
| `-I <interface>` | Responder | Interface to listen and poison on |
| `-t <target>` / `-tf <file>` | ntlmrelayx | Relay target(s), for example `smb://<host>` |
| `-smb2support` | ntlmrelayx | Accept SMB2 connections on the listening server |
| `--no-http-server` | ntlmrelayx | Do not start the HTTP listener |
| `-c "<command>"` | ntlmrelayx | Command to run on an SMB target after a successful relay |
| `-hashes <LM>:<NT>` | Impacket | Authenticate with hashes instead of a password |
| `/pth:<NT>` | xfreerdp | Authenticate with an NT hash (Restricted Admin mode only) |
| `/user:`, `/domain:`, `/ntlm:`, `/run:` | Mimikatz `sekurlsa::pth` | Identity, hash and program to start |
| `-m 1000` / `-m 5600` | hashcat | NT hash / Net-NTLMv2 response |

## Common mistakes

- Trying to pass a Net-NTLMv2 response as if it were a hash. Captured
  responses can only be cracked or relayed live.
- Relaying to hosts that require signing, or relaying an account that is not
  an administrator on the target, then blaming the tool.
- Running Responder in a production network without agreement: poisoning
  breaks name resolution for real users while it runs.
- Using a local, non-RID-500 administrator hash for PsExec and concluding the
  hash is wrong, when remote UAC filtering blocked it.
- Expecting `xfreerdp /pth` to work against servers without Restricted Admin
  mode.

## Detection opportunities

| Attack | Signals |
|---|---|
| LLMNR/NBT-NS poisoning | Name-resolution answers from hosts that are not DNS servers; honey names (query a name that does not exist and alert when anyone answers); IDS rules for LLMNR responses |
| Capture by forced authentication | Outbound SMB (445) or WebDAV to unusual internal hosts or the internet |
| Relay | 4624 network logons where the `IpAddress` is not the computer named in `WorkstationName`; the same account authenticating to several servers within seconds; logons from the relaying host |
| Pass-the-hash | On the source host, 4624 logon type 9 (`NewCredentials`) with logon process `seclogo` and a 4648 (Mimikatz `pth`); on targets, NTLM network logons (type 3) from workstations to workstations, often with local administrator accounts |
| Cracking | Not visible; detect the dump that produced the hash |

NTLM operational logs (`Microsoft-Windows-NTLM/Operational`) record NTLM use
once the "Restrict NTLM: Audit" policies are enabled, which is also the first
step to removing NTLM.

## Mitigation

- Require SMB signing on all servers and clients; require LDAP signing and
  channel binding on domain controllers; enable Extended Protection for
  Authentication on IIS-based services such as AD CS web enrollment and
  Exchange.
- Disable LLMNR (Group Policy "Turn off multicast name resolution"), NetBIOS
  over TCP/IP and, where not needed, mDNS.
- Set the LAN Manager authentication level to "Send NTLMv2 response only.
  Refuse LM & NTLM" (5).
- Audit NTLM, then restrict it server by server; put privileged accounts in
  the Protected Users group, which cannot use NTLM.
- Give every computer a unique local administrator password with Windows
  LAPS, keep remote UAC filtering on (`LocalAccountTokenFilterPolicy` unset
  or 0) and deny network logon to local accounts by Group Policy.
- Block outbound SMB and WebDAV to the internet at the perimeter.
- Protect LSASS (LSA protection, Credential Guard) so hashes are harder to
  obtain in the first place.
