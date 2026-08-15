# Data Boundaries

Status date: 2026-08-13

## Separation Principle

The neutral blind runner processes packets without expected labels. This private scorer evaluates completed outputs only after processing is finished.

## Allowed Inputs

- Completed output manifests from the neutral blind runner.
- Completed TSEL export artifacts.
- Completed baseline output artifacts.
- Private answer keys stored outside public repositories.

## Disallowed Inputs

- Raw packet processing jobs.
- Public manifests that include expected labels.
- TSEL-internal files that would require modifying or importing this scorer.

## Disallowed Outputs

- Public manifests containing private labels or expected structures.
- TSEL repository files containing private answer keys, scoring outputs, or thesis-specific scoring machinery.
- Shared evidence files that reveal answer keys unless explicitly approved as private thesis evidence.

## Intended Data Flow

1. Public packets are processed by the neutral blind runner or another approved external runner.
2. Completed outputs and run metadata are copied or referenced here.
3. Private answer keys are loaded only inside this repo.
4. The scorer writes private result tables.
5. Sanitized summaries may later be passed to evidence-packaging projects.
