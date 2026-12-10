"""Command-line interface for the scientific model registry."""
from __future__ import annotations

import argparse
import json
import sys

from .workflow import add_check, assess, create_report, list_candidates, validate_registry


def main() -> int:
    parser = argparse.ArgumentParser(prog="mor-registry", description="Evidence-based scientific model registry")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="List candidate projects")
    listing.add_argument("--query", default="")
    commands.add_parser("validate", help="Validate all model records and reports")
    new = commands.add_parser("new-report", help="Create a blank assessment report")
    new.add_argument("model_id")
    new.add_argument("--version", default=None)
    new.add_argument("--os", dest="os_name", required=True)
    new.add_argument("--architecture", required=True)
    new.add_argument("--runtime", default="")
    check = commands.add_parser("add-check", help="Record one evidence-backed check")
    check.add_argument("report_id")
    check.add_argument("--id", dest="check_id", required=True)
    check.add_argument("--category", required=True)
    check.add_argument("--status", required=True, choices=["passed", "failed", "skipped", "blocked", "not_applicable"])
    check.add_argument("--summary", required=True)
    check.add_argument("--evidence", action="append", default=[])
    evaluate = commands.add_parser("assess", help="Derive status and update the model record")
    evaluate.add_argument("report_id")
    args = parser.parse_args()

    try:
        if args.command == "list":
            print(json.dumps(list_candidates(args.query), indent=2))
        elif args.command == "validate":
            errors = validate_registry()
            if errors:
                print("\n".join(errors), file=sys.stderr)
                return 1
            print("All registry records and reports are valid.")
        elif args.command == "new-report":
            print(create_report(args.model_id, args.version, args.os_name, args.architecture, args.runtime))
        elif args.command == "add-check":
            report = add_check(args.report_id, args.check_id, args.category, args.status, args.summary, args.evidence)
            print(f"Recorded {args.check_id}; current derived status: {report['resulting_status']} (run assess to update the linked model record).")
        elif args.command == "assess":
            report, record_path = assess(args.report_id)
            print(f"{report['resulting_status']}: {record_path}")
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
