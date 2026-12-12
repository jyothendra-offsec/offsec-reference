# Maintaining a release

Review content changes against the source used by the author. On a technical page, use lists for platform, shell, tools, certifications and attack. Give a tool version in its entry when known. Use domain for the subject and difficulty for the expected starting level. The generator supports foundational, intermediate and advanced. Add sources to the manifest and reference their keys in front matter.

To mark a page verified, include last_verified as YYYY-MM-DD, environment with the tested software versions, evidence describing the observed outcome, and a source key. A successful build validates structure. A reviewer must validate the technical claim. Mark stale material needs-review and explain the affected section. For a retired method, use deprecated and link to its replacement.

Keep certification sequences in learning/. Link to canonical pages with relative Markdown links. Review the provider link and selected topics when the provider updates a syllabus. Add ATT&CK entries to the local registry only after checking the technique name, ID, tactic and platform against MITRE.

## Release review

Each quarter, review open corrections, syllabus changes, external link failures and dependency alerts. Before tagging a release, run the test suite in a full checkout, check the Pages preview at the project subpath, and record unresolved content limitations. Use patch versions for corrections, minor versions for new pages and search features, and major versions for incompatible navigation or metadata changes.

Before first public distribution, the repository owner should reconcile provenance for migrated text and code samples, confirm permission to distribute each external asset, review private notes and historical refs, and check Pages access and repository secret scanning settings. Keep evidence of permission with the release record.

## Initial release record, 2026-12-11

The review covered 14 commits reachable from main and 17 additional commits reachable from the other branch present during the review. A targeted text scan checked for common GitHub, Slack and AWS access-key formats and private-key headers. It found no matches in the scanned text. This check does not establish that historical examples are synthetic or that every credential format has been covered.

The original Markdown was migrated from earlier repository files. The origin field records that migration. It does not establish who wrote each upstream passage or whether it can be redistributed. The project license applies to original contributions. Public release is pending provenance review of legacy examples and confirmation of repository security and Pages access settings.
