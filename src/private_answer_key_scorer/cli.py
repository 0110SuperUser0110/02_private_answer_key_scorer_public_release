from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .scorer import (
    ScoringContractError,
    build_sanitized_summary,
    score_results,
    write_csv_rows,
    write_json_report,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score completed neutral-run outputs against a private answer key.")
    parser.add_argument("run_report", help="Completed run report JSON.")
    parser.add_argument("answer_key", help="Private answer-key JSON.")
    parser.add_argument("--output", help="Write the full JSON score report to this path.")
    parser.add_argument("--csv-output", help="Write per-packet score rows as CSV to this path.")
    parser.add_argument("--sanitized-summary-output", help="Write a public-safe JSON summary to this path.")
    parser.add_argument(
        "--no-strict",
        action="store_true",
        help="Allow missing or extra answer-key packets and mark missing keys as failures.",
    )
    parser.add_argument(
        "--sanitized",
        action="store_true",
        help="Redact expected statuses from the full JSON/CSV outputs.",
    )
    args = parser.parse_args(argv)

    try:
        report = score_results(
            args.run_report,
            args.answer_key,
            strict=not args.no_strict,
            sanitized=args.sanitized,
        )
        if args.output:
            write_json_report(report, args.output)
        if args.csv_output:
            write_csv_rows(report, args.csv_output)
        if args.sanitized_summary_output:
            write_json_report(build_sanitized_summary(report), args.sanitized_summary_output)
    except ScoringContractError as exc:
        print(f"scoring contract error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"file error: {exc}", file=sys.stderr)
        return 2

    if not args.output and not args.csv_output and not args.sanitized_summary_output:
        print(json.dumps(report, indent=2, sort_keys=True))

    _print_operator_summary(report, Path(args.output) if args.output else None)
    return 0 if report["failed"] == 0 else 1


def _print_operator_summary(report: dict, output_path: Path | None) -> None:
    destination = f" -> {output_path}" if output_path else ""
    print(
        f"scored {report['packet_count']} packets: "
        f"{report['passed']} passed, {report['failed']} failed{destination}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    raise SystemExit(main())
