# Contributing

Follow the [content guide](content/contributing.md) for Markdown conventions and the [design system](docs/DESIGN-SYSTEM.md) for interface changes.

Link to an original source for technical claims. Record the platform, version and review evidence when available. Leave untested claims marked unverified. Certification maps should link to the canonical topic. Submit only material you have permission to share, and remove personal data from examples.

Run `make install`, `make test` and `make build` from a full clone. For navigation, layout or search changes, run `npm ci`, `npx playwright install chromium` and `make e2e`. Include the checks you ran in the pull request.

Use the [security reporting process](SECURITY.md) for sensitive findings.

For verification evidence, certification mappings and the release cadence, follow the [release guide](docs/RELEASE.md).
