from __future__ import annotations

import csv
import json

import pytest

from private_answer_key_scorer import score_results
from private_answer_key_scorer.cli import main
from private_answer_key_scorer.scorer import ScoringContractError, write_csv_rows


def _write_json(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_scores_expected_statuses(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    _write_json(run, [{"packet_id": "p1", "status": "valid_encoding"}])
    _write_json(key, {"packets": [{"packet_id": "p1", "expected_status": "valid_encoding"}]})

    report = score_results(run, key)

    assert report["scorer_contract_version"] == "private-answer-key-scorer/v1"
    assert report["passed"] == 1
    assert report["failed"] == 0
    assert report["rows"][0]["failure_reason"] == ""


def test_scores_neutral_runner_report_object_with_provenance(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    _write_json(
        run,
        {
            "run_id": "run-001",
            "provenance": {"runner_name": "neutral-runner", "runner_version": "1.0", "tsel_commit": "abc123"},
            "packets": [{"packet_id": "p1", "status": "valid_encoding"}],
        },
    )
    _write_json(key, {"p1": {"expected_status": "valid_encoding"}})

    report = score_results(run, key)

    assert report["packet_count"] == 1
    assert report["passed"] == 1
    assert report["provenance"]["run_id"] == "run-001"
    assert report["rows"][0]["runner_name"] == "neutral-runner"


def test_accepts_expected_outcome_category_from_example_schema(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    _write_json(run, [{"packet_id": "p1", "status": "safe_failure"}])
    _write_json(key, {"packets": [{"packet_id": "p1", "expected_outcome_category": "safe_failure"}]})

    report = score_results(run, key)

    assert report["passed"] == 1


def test_normalizes_legacy_success_status_to_valid_encoding(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    _write_json(run, [{"packet_id": "p1", "status": "success"}])
    _write_json(key, {"p1": {"expected_status": "valid_encoding"}})

    report = score_results(run, key)

    assert report["passed"] == 1
    assert report["rows"][0]["actual_status"] == "valid_encoding"


def test_strict_mode_rejects_missing_answer_key_packet(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    _write_json(run, [{"packet_id": "p1", "status": "valid_encoding"}])
    _write_json(key, {"packets": []})

    with pytest.raises(ScoringContractError, match="missing answer-key packets: p1"):
        score_results(run, key)


def test_no_strict_marks_missing_answer_key_as_failure(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    _write_json(run, [{"packet_id": "p1", "status": "valid_encoding"}])
    _write_json(key, {"packets": []})

    report = score_results(run, key, strict=False)

    assert report["failed"] == 1
    assert report["rows"][0]["failure_reason"] == "missing_answer_key_packet"


def test_rejects_duplicate_run_packet_ids(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    _write_json(
        run,
        [
            {"packet_id": "p1", "status": "valid_encoding"},
            {"packet_id": "p1", "status": "valid_encoding"},
        ],
    )
    _write_json(key, {"p1": {"expected_status": "valid_encoding"}})

    with pytest.raises(ScoringContractError, match="duplicate run report packet_id: p1"):
        score_results(run, key)


def test_rejects_unsupported_status(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    _write_json(run, [{"packet_id": "p1", "status": "mystery"}])
    _write_json(key, {"p1": {"expected_status": "valid_encoding"}})

    with pytest.raises(ScoringContractError, match="unsupported status"):
        score_results(run, key)


def test_sanitized_report_redacts_expected_status(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    _write_json(run, [{"packet_id": "p1", "status": "safe_failure"}])
    _write_json(key, {"p1": {"expected_status": "safe_failure"}})

    report = score_results(run, key, sanitized=True)

    assert report["sanitized"] is True
    assert report["rows"][0]["expected_status"] == "redacted"


def test_writes_csv_rows(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    output = tmp_path / "results" / "score.csv"
    _write_json(run, [{"packet_id": "p1", "status": "valid_encoding"}])
    _write_json(key, {"p1": {"expected_status": "valid_encoding"}})

    write_csv_rows(score_results(run, key), output)

    with output.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["packet_id"] == "p1"
    assert rows[0]["passed"] == "True"


def test_cli_writes_full_csv_and_sanitized_summary(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    full_output = tmp_path / "score.json"
    csv_output = tmp_path / "score.csv"
    summary_output = tmp_path / "summary.json"
    _write_json(run, [{"packet_id": "p1", "status": "valid_encoding"}])
    _write_json(key, {"p1": {"expected_status": "valid_encoding"}})

    exit_code = main(
        [
            str(run),
            str(key),
            "--output",
            str(full_output),
            "--csv-output",
            str(csv_output),
            "--sanitized-summary-output",
            str(summary_output),
        ]
    )

    assert exit_code == 0
    assert json.loads(full_output.read_text(encoding="utf-8"))["passed"] == 1
    assert csv_output.exists()
    summary = json.loads(summary_output.read_text(encoding="utf-8"))
    assert summary["sanitized"] is True
    assert "rows" not in summary


def test_cli_returns_contract_error_code(tmp_path):
    run = tmp_path / "run.json"
    key = tmp_path / "key.json"
    run.write_text("{", encoding="utf-8")
    _write_json(key, {"packets": []})

    assert main([str(run), str(key)]) == 2
