---
title: Domain and forest trusts
description: How trust relationships extend authentication across domain and forest boundaries, why SID history makes a child-domain compromise a forest-wide risk, and the enumeration and filtering checks that bound the blast radius.
class: sensitive
status: unverified
origin: privilege-escalation/active-directory-privesc.md §8
related:
  - active-directory/fundamentals
  - active-directory/dc-vulnerabilities
  - active-directory/domain-persistence
references:
  - ms-ad-trusts
---

## Overview

A trust relationship lets one domain or forest accept authentication
assertions from another, which is necessary for organizations with
multiple domains to function as one logical enterprise — but it also
means a compromise on one side of a poorly filtered trust can reach the
other side without any additional exploitation, just by presenting a
cross-domain group membership claim the trust was never configured to
reject.

## Purpose

- Explain the trust directions and transitivity that determine what one
  domain can assert into another.
- Explain SID history and why it specifically enables child-to-parent
  and forest-root escalation.
- Give read-only enumeration for trust configuration and SID filtering
  state.

## Technical explanation

### Trust direction and transitivity

A trust is directional: a one-way trust from B to A means B trusts
A's authentication, so accounts in A can be granted access in B, not the
reverse. Trusts can also be transitive (extending automatically to
domains trusted by the trusted domain, as happens by default within a
single forest) or non-transitive (explicitly scoped to the two domains
named). Enumerating actual trust direction and transitivity — not
assuming it from the trust's stated type — is the first step in
understanding what a given compromise can reach.

### SID history and child-to-forest-root escalation

When domains are migrated or merged, `SIDHistory` lets an account retain
the SIDs of its identity in the old domain, so existing permissions
continue to resolve correctly. Within a single forest, a child domain's
Domain Admin has the technical capability to forge a ticket carrying the
**Enterprise Admins** group SID from the forest root in its SID history,
because, absent SID filtering, the parent domain accepts whatever SID
history a trusted child domain's ticket presents. This is why compromising
any single domain in a forest is generally treated as equivalent to
compromising the forest root, unless SID filtering is explicitly and
correctly enforced on the inter-domain trust — which it is not, by
default, for trusts within the same forest.

### Cross-forest trust risk

A trust between separate forests carries a narrower but still significant
risk: whichever authentication and authorization data the trust is
configured to accept (selective authentication versus forest-wide) and
whether SID filtering/quarantine is enabled determine how much of a
compromise on one forest's side the other forest is exposed to.

## Relevant tools

- [PowerView](tool:powerview)'s `Get-DomainTrust`/`Get-ForestTrust`
  enumerate trust relationships, direction, and transitivity directly.
- [BloodHound](tool:bloodhound) graphs trust edges alongside the rest of
  the permission graph, showing reachable escalation paths across a
  trust in context.

## Safe technical references

Enumerate domain and forest trusts, read-only:

```powershell class=assessment
Get-ADTrust -Filter *
nltest /domain_trusts /all_trusts
```

Check whether SID filtering (quarantine) is enabled on a given trust —
the setting that specifically blocks the child-to-forest-root SID history
escalation described above:

```cmd class=assessment
netdom trust CHILD.DOMAIN /domain:PARENT.DOMAIN /quarantine
```

List accounts that currently carry a non-empty SID history, which is
worth auditing for entries that no longer correspond to a legitimate
migration:

```powershell class=assessment
Get-ADUser -Filter 'SIDHistory -like "*"' -Properties SIDHistory
```

## Important parameters

| Setting | Meaning |
|---|---|
| Trust direction | Which side accepts the other's authentication |
| Transitivity | Whether the trust extends automatically to domains the trusted domain itself trusts |
| SID filtering / quarantine | Whether SID history from the trusted side is honored; disabling the escalation requires this enabled |
| Selective authentication | Cross-forest setting restricting which resources the trusted side's accounts may actually access |

## Common mistakes

- Assuming intra-forest trusts are low-risk because they are "internal";
  by default they do not filter SID history, which is the actual
  escalation path.
- Enabling SID filtering on a migration trust and then never disabling it
  once the migration completes, when the business case for keeping it
  disabled has passed — the common mistake is the inverse omission:
  forgetting to re-enable it.
- Treating forest-trust configuration as a one-time setup task rather
  than something to re-audit when trust requirements change.

## Detection opportunities

- Event 4768/4769 tickets whose PAC includes a SID history entry for a
  privileged group from a different domain than the account's own are a
  strong indicator of SID-history-based escalation.
- Unexpected creation or modification of a trust object (event 4706/4707)
  should alert immediately, since trust changes are rare, deliberate
  administrative actions.
- Authentication traffic crossing a trust boundary that selective
  authentication should have blocked indicates a cross-forest
  misconfiguration being exploited or tested.

## Mitigation

- Enable SID filtering (quarantine) on every trust where the business
  case for carrying foreign SID history has passed, including most
  intra-forest parent/child relationships post-migration.
- Use selective authentication on cross-forest trusts to scope exactly
  which resources the trusted side's accounts may reach.
- Treat any single domain's Domain Admin compromise as a forest-root
  incident unless SID filtering is confirmed enabled, and plan incident
  response accordingly.
- Periodically re-audit `SIDHistory` values for entries that no longer
  correspond to an active, legitimate migration.
