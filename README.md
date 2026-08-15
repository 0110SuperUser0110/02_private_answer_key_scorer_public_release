# Private Answer-Key Scorer

Current status: thesis-ready local scorer foundation. Unit tests passed on 2026-08-13. See `the thesis testing readiness and gap plan` for the system-level readiness assessment.

Status date: 2026-08-13

This project owns private answer-key scoring for the thesis testing products. It exists outside TSEL so expected labels, private answer keys, scoring logic, and score outputs do not enter the TSEL repository or public packet manifests.

## Scope

This repo is responsible for comparing completed TSEL or baseline outputs against private expected structures after processing is finished.

Planned scoring categories:

- Valid encoding
- Valid partial encoding
- Safe failure
- Unexpected invalid output
- Unexpected success
- Unexpected crash
- Unsupported loader cases

## Boundary Rules

- This folder is its own independent Git repo rooted at `02_private_answer_key_scorer`.
- Use a privacy-first Git workflow: inspect status and diff before staging.
- Do not stage, commit, or push unless that action is explicitly requested.
- Do not store private labels or answer keys in TSEL.
- Do not store private labels or answer keys in public manifests.
- Do not import this repo from TSEL.
- Do not run blind packet processing from this repo.
- Do not commit private answer keys, generated corpora, completed outputs, scorer results, or local/private configs.
- Consume only completed outputs from the neutral blind evaluation runner, TSEL exports, or approved baseline runs.
- Keep raw private answer keys and generated scorer results local/private unless an explicit evidence-packaging step approves sanitized release.

## Folder Layout

- `config/` - placeholder run configuration examples only.
- `docs/` - boundary and data-flow notes.
- `private_answer_keys/` - local-only private answer keys. Do not commit real keys.
- `completed_outputs/` - local-only completed outputs to be scored after processing.
- `scorer_results/` - local-only score tables and diagnostics produced by this scorer.
- `src/private_answer_key_scorer/` - scorer package and CLI entrypoint.
- `tests/` - sanitized unit tests only.

## Setup

From this repo:

```powershell
python -m pip install -e .
```

For one-off checkout use without installing:

```powershell
$env:PYTHONPATH = "src"
```

## Usage

Run the scorer against a completed run report and a private answer key:

```powershell
private-answer-key-scorer completed_outputs\run_report.json private_answer_keys\answer_key.json --output scorer_results\score_report.json --csv-output scorer_results\score_rows.csv --sanitized-summary-output scorer_results\sanitized_summary.json
```

The command returns exit code `0` when all rows pass, `1` when any row fails, and `2` for malformed inputs or file errors.

## Git Audit Commands

Run these before any future staging step:

```powershell
git status --short
git diff
git check-ignore -v private_answer_keys/example_real_key.json completed_outputs/example_output.json scorer_results/example_scores.csv
```

## Current State

The scorer implements `private-answer-key-scorer/v1`:

- Completed run reports may be a JSON list of packets or an object with a `packets` list.
- Private answer keys may be an object keyed by packet id or an object with a `packets` list.
- Each scored row compares normalized `status` from the run report to `expected_status` or `expected_outcome_category` from the answer key.
- Strict mode rejects missing keys, extra keys, duplicate packet ids, malformed JSON, missing fields, and unsupported statuses.
- Outputs are available as full JSON, per-packet CSV, and public-safe sanitized summary JSON.

See `docs/SCORING_CONTRACT_V1.md` for the input and output contract.

## Security and Privacy

This repository is expected to handle private evaluation material in future development. Real answer keys, generated corpora, completed run outputs, local score results, and local/private configs must remain uncommitted.

See `SECURITY.md` for the current trust boundary.

## License Status

No software license has been selected yet.

## Upstream/Downstream Relationship

Expected upstream source:

- `01_neutral_blind_evaluation_runner` produces completed, blinded run outputs and metadata.

Expected downstream consumers:

- Timeline, missingness, baseline, model-comparison, and reproducibility projects may consume sanitized score tables after private scoring is complete.

TSEL remains an external artifact only. This project may reference completed TSEL output files, output hashes, TSEL commit identifiers, and runtime metadata, but it must not modify TSEL or place private scoring material inside TSEL.
