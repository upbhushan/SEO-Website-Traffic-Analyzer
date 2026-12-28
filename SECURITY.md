# Security policy

## Reporting a vulnerability

Please do not open a public issue. Use **Security → Report a vulnerability** on this repository's
GitHub page and include the steps to reproduce it. Fixes are made on the `main` branch.

## How the app handles data

- Uploaded files are read in memory and are never written to disk or sent to another service.
- The app needs no passwords, API keys or environment variables.
- Uploads are limited to 20 MB, and a ZIP to 50 CSV files and 50 MB unpacked.
- The app has **no login**. Run it on your own computer, or put it behind a login before hosting it
  with real data.
- Never commit real Search Console exports. Everything in `sample_data/` is made up.

Dependencies are locked with hashes, updated by Dependabot and scanned by `pip-audit` in CI.
