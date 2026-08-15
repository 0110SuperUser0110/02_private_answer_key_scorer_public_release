# Security Model

Status date: 2026-08-13

This project contains a local-only scorer and CLI. It does not contain network services, credentials, or external integrations.

## Trust Boundary

The scorer sits after blind processing is complete. It may load private answer keys and completed outputs, compare them locally, and write private score results. TSEL and public packet manifests remain outside this private trust boundary.

## Material That Must Stay Out of Git

- Real private answer keys
- Generated corpora
- Completed TSEL or baseline outputs
- Local score tables and diagnostics
- Local/private configs
- Credentials, tokens, keys, cookies, and environment files

The `.gitignore` file excludes the local data folders and common local/runtime artifacts. Example configuration files must use fake placeholder values only.

## Current Limitations

- CI is configured for tests and linting, but remote execution should only be enabled after confirming no private fixtures are committed.
- Secret scanning must be run before any push to a remote host.
- Structure-level scoring is intentionally deferred until private expected structures are finalized.

## Pre-Push Privacy Checklist

Run these before any remote push:

```powershell
git status --short
git diff --cached
git check-ignore -v private_answer_keys/example_real_key.json completed_outputs/example_output.json scorer_results/example_scores.csv
```

Confirm that no private answer keys, completed outputs, local result tables, local configs, credentials, or generated corpora are staged.
