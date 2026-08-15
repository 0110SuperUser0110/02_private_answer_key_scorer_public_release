# TODO

Status date: 2026-08-13

Runnability, strict validation, JSON/CSV outputs, and sanitized summary export are in place. The remaining work is about connecting this scorer to finalized upstream manifests and approved thesis evidence packaging.

## Immediate Organization

- Run the documented Git audit commands before staging any scaffold or code changes.
- Confirm the completed-output manifest shape from `01_neutral_blind_evaluation_runner`.
- Reconcile the finalized upstream manifest with `docs/SCORING_CONTRACT_V1.md`.
- Define allowed input locations for completed outputs.
- Define allowed output locations for private scorer results.
- Decide which outputs can be sanitized for thesis evidence packaging.

## Implementation Tasks

- Add any structure-level scoring needed after expected structures are finalized.
- Add approved evidence-packaging export once public/private release rules are decided.
- Add integration tests against sanitized sample outputs from `01_neutral_blind_evaluation_runner`.

## Quality Tasks

- Add CI for unit tests.
- Add secret scanning before any remote push.
- Add a release checklist for thesis scoring runs.

## Non-Goals

- Do not process raw public packets.
- Do not call TSEL directly for blind runs.
- Do not generate mock corpora.
- Do not implement baselines.
- Do not export private labels to public manifests.
- Do not add files to the TSEL repository.

## Pre-Stage Audit Commands

```powershell
git status --short
git diff
git check-ignore -v private_answer_keys/example_real_key.json completed_outputs/example_output.json scorer_results/example_scores.csv
```
