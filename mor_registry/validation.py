"""Load and validate registry records and compatibility reports."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "registry" / "schemas"


def load_schema(name: str) -> dict[str, Any]:
    path = SCHEMAS / name
    with path.open(encoding="utf-8") as stream:
        schema = json.load(stream)
    Draft202012Validator.check_schema(schema)
    return schema


def validate_document(document: dict[str, Any], schema_name: str) -> list[str]:
    """Return readable validation errors; an empty list means valid."""
    validator = Draft202012Validator(load_schema(schema_name), format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(document), key=lambda error: list(map(str, error.path)))
    return [f"{'/'.join(map(str, error.path)) or '<root>'}: {error.message}" for error in errors]


def validate_file(path: str | Path, schema_name: str) -> list[str]:
    with Path(path).open(encoding="utf-8") as stream:
        document = json.load(stream)
    return validate_document(document, schema_name)
