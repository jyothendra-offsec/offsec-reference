---
title: Defense evasion
description: How the source notes evade and disable endpoint defenses — payload generation, encryption, process injection and security-control bypasses — explained with the telemetry and hardening that counter each.
class: sensitive
---

Defense evasion covers everything done to keep code running despite endpoint
protection: changing how payloads look, hiding where they run, and switching
controls off. The source notes (OSCP chapter 5, and OSEP chapters 5, 8 and
14) contain working evasion code. These pages keep the topics and their
names, explain the mechanisms, and focus on detection and hardening. No
payloads, bypass strings or build steps are reproduced.

> [!IMPORTANT]
> Evasion work against production endpoints needs explicit approval. Turning
> off a client's protection, even briefly, exposes real systems.

## Pages

| Page | Covers | Main counter-measures |
|---|---|---|
| [Antivirus and EDR](antivirus-and-edr.md) | Detection layers, encryption and encoding, Shellter and Veil, sandbox checks, checking protection state | Tamper protection, cloud protection, HVCI, central telemetry |
| [Payloads and frameworks](payloads-and-frameworks.md) | Metasploit, msfvenom formats, staged and stageless payloads, C#, C/C++, DLL, PowerShell, web shells, encryptors | App Control, egress filtering, AMSI, LAPS |
| [Process injection](process-injection.md) | Self-injection, remote threads, section mapping, APC, hollowing, remote loading | Sysmon 8/10/25, EDR memory scanning, ASR |
| [Security control bypass](security-control-bypass.md) | AppLocker and CLM, AMSI, Defender, LSA protection, firewall, RDP Restricted Admin | App Control block rules, script-block logging, LSA protection, Credential Guard |

User Account Control bypasses (OSEP 8.6) are on the
[User Account Control](../windows-security/user-account-control.md) page.

## Layered view

| Attacker step | Control that should stop it | Evidence if it does not |
|---|---|---|
| Payload lands on disk | Antivirus signatures, App Control | File creation events, Defender 1116 |
| Script or loader runs | App Control, CLM, AMSI | Event 4104, AppLocker 8004/8007, AMSI detection |
| Code injected or hollowed | EDR behaviour rules, ASR | Sysmon 8, 10, 25 |
| Protection switched off | Tamper protection, LSA protection | Defender 5001/5007/5013, driver load events |
| Callback to the tester | Egress filtering, proxy | Proxy and firewall logs |

## Verifying a host's defenses

Read-only commands that report each control's state are collected on
[Antivirus and EDR](antivirus-and-edr.md#safe-technical-references) and
[Security control bypass](security-control-bypass.md#safe-technical-references).
They are useful in configuration reviews and as the first step of an
authorized assessment, because they show which controls are in force without
triggering them.
