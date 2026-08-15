# Scoring Contract v1

Status date: 2026-08-13

Contract id: `private-answer-key-scorer/v1`

This contract defines the JSON files accepted by the private answer-key scorer. Files may contain private thesis material and must remain local unless an explicit evidence-packaging step approves a sanitized export.

## Completed Run Report

The run report must be JSON. It may be either a list of packet result objects or an object with a `packets` list.

Required per packet:

- `packet_id`: non-empty string.
- `status`: one supported status string.

Optional report-level provenance fields may appear at top level or inside `provenance`:

- `run_id`
- `runner_name`
- `runner_version`
- `tsel_commit`

Example:

```json
{
  "run_id": "run-001",
  "provenance": {
    "runner_name": "neutral-blind-evaluation-runner",
    "runner_version": "1.0.0",
    "tsel_commit": "abc123"
  },
  "packets": [
    {
      "packet_id": "packet_001",
      "status": "valid_encoding"
    }
  ]
}
```

## Private Answer Key

The private answer key must be JSON. It may be either an object keyed by packet id or an object with a `packets` list.

Required per packet:

- `packet_id`: non-empty string when using the `packets` list form.
- `expected_status`: one supported status string.

The scorer also accepts `expected_outcome_category` as an alias for `expected_status` to match the early example configuration.

Example:

```json
{
  "packets": [
    {
      "packet_id": "packet_001",
      "expected_status": "valid_encoding"
    }
  ]
}
```

## Supported Statuses

- `valid_encoding`
- `valid_partial_encoding`
- `safe_failure`
- `unexpected_invalid_output`
- `unexpected_success`
- `unexpected_crash`
- `unsupported_loader_case`

The legacy run status `success` is normalized to `valid_encoding`.

## Strict Matching

Strict mode is the default. In strict mode:

- every run-report packet must have exactly one answer-key packet;
- answer-key packets absent from the run report are rejected;
- duplicate packet ids are rejected;
- malformed JSON and unsupported statuses are rejected.

Use `--no-strict` only for exploratory local debugging. Thesis score tables should use strict mode.

## Outputs

The full JSON report contains:

- scorer contract version;
- generation timestamp;
- provenance;
- packet counts and pass rate;
- validation mismatch lists;
- per-packet rows.

CSV output uses these stable columns:

- `packet_id`
- `expected_status`
- `actual_status`
- `passed`
- `failure_reason`
- `run_id`
- `runner_name`
- `runner_version`
- `tsel_commit`

Sanitized summary output excludes per-packet rows and expected labels.
