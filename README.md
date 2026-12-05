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

## Content

The reference is plain Markdown under [`content/`](content/), split into short
pages by category. Start with [Getting started](content/getting-started.md),
which covers conventions, placeholders and tool sources.

| Category | Folder |
|----------|--------|
| Information gathering | [`content/information-gathering/`](content/information-gathering/) |
| Linux privilege escalation | [`content/linux-privilege-escalation/`](content/linux-privilege-escalation/) |
| Windows privilege escalation | [`content/windows-privilege-escalation/`](content/windows-privilege-escalation/) |
| Active Directory | [`content/active-directory/`](content/active-directory/) |
| Tunneling and pivoting | [`content/tunneling-and-pivoting/`](content/tunneling-and-pivoting/) |
| Post-exploitation | [`content/post-exploitation/`](content/post-exploitation/) |

Page order and the homepage's featured pages are set in
[`content/_site.json`](content/_site.json).

## Tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -t . -v
```

`tests/test_content_preservation.py` compares `content/` with the original
single-file layout at commit `42dec82`: every command line and every sentence
must still be present. Deliberate differences are listed, with reasons, in
`tests/content_preservation_exceptions.json`.
