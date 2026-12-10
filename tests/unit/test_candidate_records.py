import json
from pathlib import Path

from mor_registry.workflow import validate_registry

ROOT = Path(__file__).resolve().parents[2]


def test_all_researched_model_records_and_reports_validate():
    assert validate_registry() == []


def test_researched_candidates_have_linked_metadata_only_reports():
    for model_id in ("cantera", "openfoam", "helics"):
        record = json.loads((ROOT / f"registry/records/{model_id}.json").read_text(encoding="utf-8"))
        assert record["compatibility"] == "metadata_only"
        report_id = record["assessment"]["report_id"]
        report = json.loads((ROOT / f"registry/reports/{report_id}.json").read_text(encoding="utf-8"))
        assert report["model_id"] == model_id
        assert report["model_version"] == record["version"]
        assert report["resulting_status"] == "metadata_only"
        assert {check["category"] for check in report["checks"]} >= {"metadata", "license"}
        assert all(check["evidence"] for check in report["checks"])


def test_candidate_catalog_is_valid_json_and_keeps_other_leads_unassessed():
    catalog = json.loads((ROOT / "registry/catalog/candidates.json").read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in catalog["candidates"]}
    assert {"cantera", "openfoam", "helics"} <= by_id.keys()
    for model_id in ("cantera", "openfoam", "helics"):
        assert by_id[model_id]["compatibility"] == "metadata_only"
    assert by_id["mosaik"]["compatibility"] == "not_assessed"
