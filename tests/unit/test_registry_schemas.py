import json
from pathlib import Path

from mor_registry.validation import load_schema, validate_document

ROOT = Path(__file__).resolve().parents[2]


def test_model_schema_is_valid_json_schema():
    assert load_schema("model.schema.json")["$schema"].endswith("2020-12/schema")


def test_compatibility_report_schema_is_valid_json_schema():
    assert load_schema("compatibility-report.schema.json")["$schema"].endswith("2020-12/schema")


def test_minimal_model_record_passes():
    record = {
        "id": "example-model",
        "name": "Example Model",
        "domain": ["test"],
        "purpose": "A fixture used to test registry validation.",
        "lifecycle": "candidate",
        "compatibility": "not_assessed",
        "assessment": {
            "date": "2026-12-10",
            "assessor": "automated-test",
            "evidence": ["Synthetic test fixture; not a real software assessment."],
        },
    }
    assert validate_document(record, "model.schema.json") == []


def test_invalid_compatibility_state_is_rejected():
    record = {
        "id": "example-model", "name": "Example", "domain": ["test"],
        "purpose": "Fixture", "lifecycle": "candidate",
        "compatibility": "probably_works",
        "assessment": {"date": "2026-12-10", "assessor": "test", "evidence": []},
    }
    errors = validate_document(record, "model.schema.json")
    assert any("compatibility" in error for error in errors)
