# Security policy

## Supported version

Security fixes are applied to the latest tagged release and the `main` branch.

## Report a vulnerability

Please use [GitHub private vulnerability reporting](https://github.com/LivelyPuer/research-platform-market/security/advisories/new). Do not include exploit details, private data, or credentials in a public issue.

## Trust boundaries

The report generator is designed for researched JSON, not arbitrary code:

- JSON is strictly parsed; duplicate keys, non-finite numbers, oversized inputs, and unsafe output URLs are rejected or removed.
- Icon processing is disabled by default. `--embed-icons` explicitly enables reviewed inline raster data and public URL downloads.
- Local `icon_path` reads require `--allow-local-icons`, resolve symlinks, and cannot leave the input JSON directory.
- Public icon downloads reject credentials, localhost, non-public resolved addresses, unsafe redirects, unsupported formats, and configured size limits.
- Output files are written atomically and are not replaced unless `--force` is present.
- Generated dashboards use a restrictive Content Security Policy and contain no remote scripts, fonts, analytics, forms, cookies, or trackers.

DNS validation cannot remove every rebinding risk from a general-purpose URL client. Keep icon embedding disabled for untrusted URLs or run the generator in a network sandbox.

## Responsible research

Respect robots.txt, platform terms, rate limits, authentication boundaries, copyright, and database rights. A public icon URL or storefront page does not by itself grant permission to redistribute its contents.
