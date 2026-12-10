#!/usr/bin/env python3
"""One-request JSON worker for the Cantera side of Experiment 001.

Read one request object from stdin and write one response object to stdout.
Diagnostics and errors go to stderr; stdout is reserved for JSON.
"""
from __future__ import annotations

import json
import sys

from cantera_adapter import run_request


def main() -> int:
    try:
        request = json.load(sys.stdin)
        response = run_request(request)
        json.dump(response, sys.stdout, separators=(",", ":"), allow_nan=False)
        sys.stdout.write("\n")
        return 0
    except Exception as exc:
        print(f"Cantera adapter error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
