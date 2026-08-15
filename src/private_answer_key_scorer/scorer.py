from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

SCORING_CONTRACT_VERSION = "private-answer-key-scorer/v1"

ALLOWED_STATUSES = {
    "valid_encoding",
    "valid_partial_encoding",
    "safe_failure",
    "unexpected_invalid_output",
    "unexpected_success",
    "unexpected_crash",
    "unsupported_loader_case",
}

STATUS_ALIASES = {
    "success": "valid_encoding",
    "valid partial encoding": "valid_partial_encoding",
    "safe failure": "safe_failure",
    "unexpected invalid output": "unexpected_invalid_output",
    "unexpected success": "unexpected_success",
    "unexpected crash": "unexpected_crash",
    "unsupported loader cases": "unsupported_loader_case",
    "unsupported loader case": "unsupported_loader_case",
}

RESULT_COLUMNS = [
    "packet_id",
    "expected_status",
    "actual_status",
    "passed",
    "failure_reason",
    "run_id",
    "runner_name",
    "runner_version",
    "tsel_commit",
]


class ScoringContractError(ValueError):
    """Raised when scorer inputs do not satisfy the v1 scoring contract."""


@dataclass(frozen=True)
class RunPacket:
    packet_id: str
    status: str


@dataclass(frozen=True)
class AnswerKeyPacket:
    packet_id: str
    expected_status: str


@dataclass(frozen=True)
class Provenance:
    run_id: str | None = None
    runner_name: str | None = None
    runner_version: str | None = None
    tsel_commit: str | None = None
    scorer_contract_version: str = SCORING_CONTRACT_VERSION


def score_results(
    run_report_path: str | Path,
    answer_key_path: str | Path,
    *,
    strict: bool = True,
    sanitized: bool = False,
) -> dict[str, Any]:
    run_report = _load_run_report(run_report_path)
    answer_key = _load_answer_key(answer_key_path)
    key_by_packet = {packet.packet_id: packet for packet in answer_key}
    run_packet_ids = {packet.packet_id for packet in run_report["packets"]}
    key_packet_ids = set(key_by_packet)

    missing_keys = sorted(run_packet_ids - key_packet_ids)
    extra_keys = sorted(key_packet_ids - run_packet_ids)
    if strict and (missing_keys or extra_keys):
        parts = []
        if missing_keys:
            parts.append(f"missing answer-key packets: {', '.join(missing_keys)}")
        if extra_keys:
            parts.append(f"answer-key packets absent from run report: {', '.join(extra_keys)}")
        raise ScoringContractError("; ".join(parts))

    rows = []
    for result in run_report["packets"]:
        expected = key_by_packet.get(result.packet_id)
        expected_status = expected.expected_status if expected else None
        actual_status = result.status
        passed = expected_status == actual_status
        rows.append(
            {
                "packet_id": result.packet_id,
                "expected_status": _maybe_redact(expected_status, sanitized),
                "actual_status": actual_status,
                "passed": passed,
                "failure_reason": "" if passed else _failure_reason(expected_status, actual_status),
                "run_id": run_report["provenance"].run_id,
                "runner_name": run_report["provenance"].runner_name,
                "runner_version": run_report["provenance"].runner_version,
                "tsel_commit": run_report["provenance"].tsel_commit,
            }
        )

    passed_count = sum(1 for row in rows if row["passed"])
    failed_count = len(rows) - passed_count
    return {
        "scorer_contract_version": SCORING_CONTRACT_VERSION,
        "generated_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "sanitized": sanitized,
        "provenance": asdict(run_report["provenance"]),
        "packet_count": len(rows),
        "passed": passed_count,
        "failed": failed_count,
        "pass_rate": passed_count / len(rows) if rows else 0.0,
        "strict": strict,
        "validation": {
            "missing_answer_key_packets": missing_keys,
            "extra_answer_key_packets": extra_keys,
        },
        "rows": rows,
    }


def write_json_report(report: dict[str, Any], output_path: str | Path) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_csv_rows(report: dict[str, Any], output_path: str | Path) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(report["rows"])


def build_sanitized_summary(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "scorer_contract_version": report["scorer_contract_version"],
        "generated_at_utc": report["generated_at_utc"],
        "sanitized": True,
        "packet_count": report["packet_count"],
        "passed": report["passed"],
        "failed": report["failed"],
        "pass_rate": report["pass_rate"],
        "provenance": report["provenance"],
    }


def _load_run_report(path: str | Path) -> dict[str, Any]:
    payload = _load_json(path, "run report")
    packets_payload: Any
    provenance_payload: dict[str, Any]
    if isinstance(payload, list):
        packets_payload = payload
        provenance_payload = {}
    elif isinstance(payload, dict) and isinstance(payload.get("packets"), list):
        packets_payload = payload["packets"]
        provenance_payload = _extract_provenance(payload)
    else:
        raise ScoringContractError("run report must be a list or an object containing a packets list")

    packets = _parse_run_packets(packets_payload)
    return {"packets": packets, "provenance": Provenance(**provenance_payload)}


def _load_answer_key(path: str | Path) -> list[AnswerKeyPacket]:
    payload = _load_json(path, "answer key")
    if isinstance(payload, dict) and isinstance(payload.get("packets"), list):
        packets_payload = payload["packets"]
    elif isinstance(payload, dict):
        packets_payload = [{"packet_id": key, **value} for key, value in payload.items() if isinstance(value, dict)]
    else:
        raise ScoringContractError("answer key must be an object or an object containing a packets list")
    return _parse_answer_key_packets(packets_payload)


def _load_json(path: str | Path, label: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise ScoringContractError(f"{label} file does not exist: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ScoringContractError(f"{label} is not valid JSON: {exc.msg} at line {exc.lineno}") from exc


def _parse_run_packets(payload: Any) -> list[RunPacket]:
    if not isinstance(payload, list):
        raise ScoringContractError("run report packets must be a list")
    packets = []
    seen = set()
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise ScoringContractError(f"run report packets[{index}] must be an object")
        packet_id = _required_text(item, "packet_id", f"run report packets[{index}]")
        status = _normalize_status(_required_text(item, "status", f"run report packet {packet_id}"))
        if packet_id in seen:
            raise ScoringContractError(f"duplicate run report packet_id: {packet_id}")
        seen.add(packet_id)
        packets.append(RunPacket(packet_id=packet_id, status=status))
    return packets


def _parse_answer_key_packets(payload: Any) -> list[AnswerKeyPacket]:
    if not isinstance(payload, list):
        raise ScoringContractError("answer key packets must be a list")
    packets = []
    seen = set()
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise ScoringContractError(f"answer key packets[{index}] must be an object")
        packet_id = _required_text(item, "packet_id", f"answer key packets[{index}]")
        expected_status = item.get("expected_status", item.get("expected_outcome_category"))
        if not isinstance(expected_status, str) or not expected_status.strip():
            raise ScoringContractError(f"answer key packet {packet_id} requires expected_status")
        normalized_expected = _normalize_status(expected_status)
        if packet_id in seen:
            raise ScoringContractError(f"duplicate answer key packet_id: {packet_id}")
        seen.add(packet_id)
        packets.append(AnswerKeyPacket(packet_id=packet_id, expected_status=normalized_expected))
    return packets


def _required_text(item: dict[str, Any], field: str, label: str) -> str:
    value = item.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ScoringContractError(f"{label} requires non-empty {field}")
    return value.strip()


def _normalize_status(status: str) -> str:
    normalized = status.strip().lower().replace("-", "_").replace(" ", "_")
    normalized = STATUS_ALIASES.get(normalized, normalized)
    if normalized not in ALLOWED_STATUSES:
        allowed = ", ".join(sorted(ALLOWED_STATUSES))
        raise ScoringContractError(f"unsupported status {status!r}; expected one of: {allowed}")
    return normalized


def _extract_provenance(payload: dict[str, Any]) -> dict[str, Any]:
    provenance = payload.get("provenance", {})
    if provenance is None:
        provenance = {}
    if not isinstance(provenance, dict):
        raise ScoringContractError("run report provenance must be an object when provided")
    merged = {
        "run_id": payload.get("run_id", provenance.get("run_id")),
        "runner_name": payload.get("runner_name", provenance.get("runner_name")),
        "runner_version": payload.get("runner_version", provenance.get("runner_version")),
        "tsel_commit": payload.get("tsel_commit", provenance.get("tsel_commit")),
    }
    return {key: _optional_text(value, f"provenance.{key}") for key, value in merged.items()}


def _optional_text(value: Any, label: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ScoringContractError(f"{label} must be non-empty text when provided")
    return value.strip()


def _failure_reason(expected_status: str | None, actual_status: str) -> str:
    if expected_status is None:
        return "missing_answer_key_packet"
    return f"expected_{expected_status}_got_{actual_status}"


def _maybe_redact(value: str | None, sanitized: bool) -> str | None:
    if value is None:
        return None
    if sanitized:
        return "redacted"
    return value


def validate_result_columns(rows: Iterable[dict[str, Any]]) -> None:
    missing_columns = [column for row in rows for column in RESULT_COLUMNS if column not in row]
    if missing_columns:
        raise ScoringContractError(f"result rows missing required columns: {', '.join(sorted(set(missing_columns)))}")
