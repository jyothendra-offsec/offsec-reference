# offsec-reference

A command reference for offensive security engineers — enumeration, privilege
escalation, pivoting/tunneling, and post-exploitation. This is the kind of
cheat sheet you keep open during an **authorized** penetration test, a red-team
engagement, a CTF, or while studying for OSCP / CRTP / PNPT.

> **Scope / authorization.** Everything here is dual-use tradecraft that is
> publicly documented (HackTricks, PayloadsAllTheThings, GTFOBins, the OSCP/CRTP
> syllabi, tool docs). Run it only against systems you own or are explicitly
> contracted to test, with a signed scope/RoE. Unauthorized use is a crime in
> most jurisdictions. Nothing here is destructive (no ransomware/DoS), and it is
> not a tool for mass or indiscriminate targeting.

## Layout

```
information-gathering/
  information-gathering.md      # OSINT, DNS, scanning, per-service + web enum
privilege-escalation/
  linux-privesc.md              # Linux local privesc
  windows-privesc.md            # Windows local privesc
  active-directory-privesc.md   # AD: Kerberoast, AS-REP, DCSync, delegation, ACLs, ADCS
tunneling/
  tunneling-pivoting.md         # SSH, chisel, ligolo-ng, socat, proxychains, port fwd
post-exploitation/
  post-exploitation.md          # Looting, creds, lateral movement, persistence basics
```

## How to use

1. **Enumerate before you escalate.** Every file starts with enumeration — run
   those first and let the output tell you which exploit path applies.
2. Prefer automated enumeration scripts (LinPEAS/WinPEAS/BloodHound) to get a
   map, then fall back to the manual commands here to confirm and exploit.
3. Placeholders are in `UPPER_CASE` — `TARGET_IP`, `DOMAIN`, `USER`, `DC_IP`,
   `ATTACKER_IP`, etc. Substitute before running.

## Conventions

- `#` = root/SYSTEM shell, `$` = low-priv shell, `PS>` = PowerShell, `C:\>` = cmd.
- `attacker$` = your box (Kali/Parrot), `victim$` = the target.

## Common tool sources (download to your own box)

- PEASS-ng (LinPEAS / WinPEAS): https://github.com/peass-ng/PEASS-ng
- GTFOBins: https://gtfobins.github.io  — LOLBAS: https://lolbas-project.github.io
- PayloadsAllTheThings: https://github.com/swisskyrepo/PayloadsAllTheThings
- Impacket: https://github.com/fortra/impacket
- BloodHound / SharpHound: https://github.com/SpecterOps/BloodHound
- chisel: https://github.com/jpillora/chisel — ligolo-ng: https://github.com/nicocha30/ligolo-ng
