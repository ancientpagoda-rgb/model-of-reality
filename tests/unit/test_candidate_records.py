import json
from pathlib import Path

from mor_registry.workflow import validate_registry

ROOT = Path(__file__).resolve().parents[2]


def test_all_researched_model_records_and_reports_validate():
    assert validate_registry() == []


def test_candidate_catalog_is_valid_json_and_keeps_unverified_entries_unassessed():
    catalog = json.loads((ROOT / "registry/catalog/candidates.json").read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in catalog["candidates"]}
    assert {"cantera", "openfoam", "helics"} <= by_id.keys()
    for model_id in ("cantera", "openfoam", "helics"):
        assert by_id[model_id]["compatibility"] == "not_assessed"
