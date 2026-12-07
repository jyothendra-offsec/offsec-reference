---
title: Sources and credits
description: The study notes this reference is built from, how they were migrated, who wrote them, and the third-party projects and documentation it links to.
type: guide
related:
  - content-policy
  - contributing
---

## Source documents

The technical pages are rewritten from two sets of personal study notes by
**Jyothendra**, the maintainer of this repository. The PDFs themselves are not
published here.

| Document | Pages | Context |
|---|---|---|
| OSCP Notes by Jyothendra | 323 | Study notes for the OffSec PEN-200 course and labs |
| OSEP Notes by Jyothendra | 223 | Study notes for the OffSec PEN-300 course and labs |

Each page lists the source sections it was built from under **Source notes**,
with the page range in the PDF and whether the section was migrated or kept as
a concept only. The full section-by-section inventory, with the destination of
every chapter and subsection, is in `docs/PDF-INVENTORY.md`, and the mapping
itself is `sources/traceability.json`. The site build fails when a section is
not mapped.

## How the notes were migrated

- Each section was read in full and rewritten in original words, organised by
  topic rather than in the order of the notes.
- Commands were kept only where they are administration, defensive or
  read-only assessment commands, and every tool option was checked against the
  tool's own help output or documentation.
- Sensitive techniques were kept as concepts: the mechanism, what defenders
  can detect, and the mitigations. See the [content policy](content-policy.md).
- Lab data was removed: IP addresses, host names, hashes, passwords and flag
  values from the course labs were replaced with placeholders.
- Material that the notes reproduced from third-party sources (tool READMEs,
  course text, cheat sheets) was replaced by links to the original.

## Course material

OffSec, PEN-200, PEN-300, OSCP and OSEP are names of OffSec Services Limited.
This reference is not affiliated with or endorsed by OffSec and does not
reproduce course material. Course pages: [PEN-200](https://www.offsec.com/courses/pen-200/)
and [PEN-300](https://www.offsec.com/courses/pen-300/).

## Third-party projects

Tools are described in the [Security tools](tools/index.md) reference with
links to their official documentation and source. The reference also links
to these community knowledge bases, which remain the work of their authors:

| Project | Maintainers | Use here |
|---|---|---|
| [MITRE ATT&CK](https://attack.mitre.org/) | The MITRE Corporation | Technique identifiers for each topic |
| [MITRE D3FEND](https://d3fend.mitre.org/) | The MITRE Corporation | Defensive technique references |
| [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/) and [WSTG](https://owasp.org/www-project-web-security-testing-guide/) | OWASP Foundation | Web security references |
| [GTFOBins](https://gtfobins.github.io/) | GTFOBins contributors | Unix binaries and their abuse conditions |
| [LOLBAS](https://lolbas-project.github.io/) | LOLBAS contributors | Windows binaries and their abuse conditions |
| [PayloadsAllTheThings](https://github.com/swisskyrepo/PayloadsAllTheThings) | Swissky and contributors | Linked, not copied |
| [HackTricks](https://book.hacktricks.wiki/) | Carlos Polop and contributors | Linked, not copied |
| [SigmaHQ](https://github.com/SigmaHQ/sigma) | Sigma project | Detection rule references |

## Credits carried over from the notes

The notes name the people behind several techniques and scripts. Those
credits are kept on the pages that discuss the work, and collected here:

| Credit in the notes | Work | Where it appears |
|---|---|---|
| Lee Holmes | PowerShell code for adjusting token privileges | [Privileges and tokens](windows-security/privileges-and-tokens.md) |
| Sektor7, ported to C# by "saulgoodman" | TryHarder process-injection loader | [Process injection](defense-evasion/process-injection.md) |
| zc00l | UAC bypass through `CMSTP.exe` | [User Account Control](windows-security/user-account-control.md) |
| Orange Tsai | UAC bypass through Event Viewer deserialization | [User Account Control](windows-security/user-account-control.md) |

Both sets of notes link to Emmanuel Solis's public repositories
([emmasolis1/oscp](https://github.com/emmasolis1/oscp) and
[emmasolis1/OSEP](https://github.com/emmasolis1/OSEP)) and website
([emmanuelsolis.com](https://www.emmanuelsolis.com/)): 24 OSCP sections, mostly
Windows privilege escalation (token privileges and the potato family),
PowerView, BloodHound, Group Policy and the methodology checklist, and six
OSEP sections. Two OSEP passages (5.2.2 and 14.5.1) refer to "my GitHub
repo for OSEP", and 14.5.1 links to
[emmanuelsolis.com/osep.html](https://www.emmanuelsolis.com/osep.html). This suggests that parts of
the notes were adapted from Emmanuel Solis's published OSCP and OSEP notes,
but the notes do not say so, and it has not been confirmed with either
author. The repository and site links are kept here so that the credit is
preserved. Binaries hosted on the site are not linked; this reference links
to each tool's upstream project instead.

The opening pages of the OSEP notes ask readers to keep testing within the
written scope of the course, exam or lab and to preserve source credits.
This reference follows both requests (see the [content policy](content-policy.md)).

## Licence

The repository does not yet include a licence file, so default copyright
applies to its text. Linked documentation and tools keep their own licences.
