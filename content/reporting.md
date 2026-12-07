---
title: Reporting and debriefs
description: How to write an assessment report that people act on — note-taking and evidence during testing, the structure of the report and of each finding, severity and CVSS, proof-of-concept detail, common mistakes, and how to run a debrief session.
type: overview
class: administration
status: unverified
related:
  - methodology
  - post-exploitation/evidence-and-cleanup
  - getting-started
references:
  - nist-800-115
  - first-cvss
  - owasp-wstg
---

The report is the product of an assessment: the testing only matters to
the client through what the report lets them understand and fix. This page
migrates chapter 16 of the OSCP notes ("Reports Writing"), reorganised,
with the tool lists trimmed to what is current.

## While testing

- **Take notes continuously,** with timestamps, the source address and the
  account used for each action. A finding written up hours later loses
  detail and accuracy.
- **Keep evidence with the note:** the command or request, its output or
  response, and a screenshot where the result is visual.
- **Organise by finding, not by day.** One folder or note per finding, with
  a severity tag, makes the report a matter of assembly.
- **Use a format that converts:** Markdown notes (Obsidian, Joplin and
  similar tools) can be turned into HTML, PDF or DOCX later. Keep drafts in
  version control.
- **Protect the notes.** They contain client data and often credentials;
  store them encrypted and delete them when the engagement's retention
  period ends.

### Screenshots

| Platform | Built in | Notes |
|---|---|---|
| Windows | Snipping Tool, `Win`+`Shift`+`S` | Rectangle, window, free-form and full screen |
| macOS | `Cmd`+`Shift`+`3` (screen), `4` (area), `5` (options and recording) | Annotate in Preview |
| Linux (GNOME) | Screenshot application, `Print Screen` | |
| All | Flameshot | Annotation and blurring |

Crop to what matters, mark the relevant part, blur passwords, hashes and
personal data that are not needed to prove the point, and name files after
the finding (`sqli-login-form-01.png`).

## Report structure

1. **Executive summary** for non-technical readers: what was tested, the
   overall result, the most important risks in business terms, and the
   recommended priorities.
2. **Scope and method:** targets, dates, testing approach (black, grey or
   white box), limitations and anything out of scope.
3. **Findings,** ordered by severity.
4. **Appendices:** tool output, lists of hosts, accounts created and
   removed, and other supporting material.

Formatting: consistent headings and a table of contents, readable fonts,
code and requests in monospaced blocks, and the same terms for the same
things throughout.

## Structure of a finding

| Part | Content |
|---|---|
| Title | What and where, for example "SQL injection in the login form" |
| Severity | Critical, High, Medium, Low or Informational, with the reasoning; optionally a [CVSS](https://www.first.org/cvss/) vector and score |
| Affected component | URL, endpoint, host, service, version |
| Description | A short plain-language explanation, then the technical cause |
| Impact | What an attacker could do, in business and technical terms |
| Proof of concept | Numbered steps from the starting position (unauthenticated, or logged in as a given role), with the exact inputs and requests, and evidence of the result |
| Likelihood | Preconditions (authentication, network position, user interaction) and how easy it is to find and exploit |
| Remediation | A specific fix, a longer-term improvement, and references (vendor advisory, OWASP guidance) |
| Optional | Affected versions, temporary mitigations, compliance impact (for example PCI DSS or ISO 27001 controls) |

The proof of concept should let the client's team reproduce the issue and
confirm their fix. It should not be more than that: show that the
vulnerability exists and what it exposes, not a full data extraction.

## Common mistakes

- **Vague findings** ("weak configuration") without the exact setting,
  location and evidence.
- **No context:** a finding not related to the client's environment and
  data reads as generic and is deprioritised.
- **Jargon in the executive summary.**
- **Severity inflation:** rating everything High makes nothing urgent.
- **Copying scanner output** as findings without confirming them.
- **Sensitive data in the report:** full password hashes, personal data
  and secrets that are not needed as proof.

## Debrief sessions

A debrief walks the client through the results. From the notes' thirteen
tips:

- **Know the audience.** Business risk and priorities for managers;
  technical detail and fixes for engineers.
- **Start with the summary,** the most critical risks first, and say what
  worked well.
- **Explain each finding** in general terms first, then how it applies to
  this environment, then the fix.
- **Prioritise:** by risk, with quick wins called out.
- **Expect questions and pushback;** bring the evidence, and work with the
  team on alternative fixes when the recommended one is not feasible.
- **Agree next steps:** owners, dates and a retest.
- **Write it down:** circulate notes of what was decided.
