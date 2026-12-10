import json
from pathlib import Path

import pytest

from mor_registry.workflow import add_check, assess, create_report, derive_status, list_candidates

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def record():
    path = ROOT / "registry" / "records" / "workflow-fixture.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    value = {
        "id": "workflow-fixture", "name": "Workflow Fixture", "domain": ["testing"],
        "purpose": "Test-only record.", "version": "fixture-v1", "lifecycle": "candidate",
        "compatibility": "not_assessed",
        "assessment": {"date": "2026-12-10", "assessor": "test", "evidence": []}
    }
    path.write_text(json.dumps(value), encoding="utf-8")
    yield value
    path.unlink(missing_ok=True)


def test_status_requires_all_gates():
    report = {"checks": [
        {"category": "metadata", "status": "passed", "evidence": ["fixture"]},
        {"category": "license", "status": "passed", "evidence": ["fixture"]},
        {"category": "installation", "status": "passed", "evidence": ["fixture"]},
        {"category": "interface", "status": "passed", "evidence": ["fixture"]},
    ]}
    assert derive_status(report) == "interface_verified"
    report["checks"].append({"category": "exchange", "status": "passed", "evidence": ["fixture"]})
    assert derive_status(report) == "interface_verified"


def test_blocking_failure_overrides_passed_gates():
    report = {"checks": [
        {"category": "metadata", "status": "passed", "evidence": ["fixture"]},
        {"category": "license", "status": "failed", "evidence": ["license review log"]},
    ]}
    assert derive_status(report) == "blocked"


def test_no_checks_means_not_assessed():
    assert derive_status({"checks": []}) == "not_assessed"


def test_passed_check_without_evidence_does_not_advance_status():
    assert derive_status({"checks": [{"category": "metadata", "status": "passed"}]}) == "not_assessed"


def test_not_applicable_requires_reason_and_evidence():
    checks = [
        {"category": "metadata", "status": "passed", "evidence": ["fixture"]},
        {"category": "license", "status": "passed", "evidence": ["fixture"]},
        {"category": "installation", "status": "passed", "evidence": ["fixture"]},
        {"category": "interface", "status": "passed", "evidence": ["fixture"]},
        {"category": "schema", "status": "passed", "evidence": ["fixture"]},
        {"category": "units", "status": "passed", "evidence": ["fixture"]},
        {"category": "coordinates", "status": "not_applicable", "summary": "Scalar-only exchange has no spatial coordinates.", "evidence": ["Interface specification"]},
        {"category": "time", "status": "passed", "evidence": ["fixture"]},
        {"category": "serialization", "status": "passed", "evidence": ["fixture"]},
        {"category": "transport", "status": "passed", "evidence": ["fixture"]},
        {"category": "exchange", "status": "passed", "evidence": ["fixture"]},
    ]
    assert derive_status({"checks": checks}) == "data_exchange_verified"
    checks[6]["evidence"] = []
    assert derive_status({"checks": checks}) == "interface_verified"


def test_scientific_validation_requires_every_earlier_gate():
    required = ["metadata", "license", "installation", "interface", "schema", "units",
                "coordinates", "time", "serialization", "transport", "exchange",
                "coupling", "reproducibility", "invariant", "benchmark"]
    checks = [{"category": category, "status": "passed", "evidence": ["fixture"]} for category in required]
    assert derive_status({"checks": checks}) == "scientifically_validated"
    without_coordinates = [check for check in checks if check["category"] != "coordinates"]
    assert derive_status({"checks": without_coordinates}) == "interface_verified"


def test_failed_benchmark_prevents_scientific_validation():
    required = ["metadata", "license", "installation", "interface", "schema", "units",
                "coordinates", "time", "serialization", "transport", "exchange",
                "coupling", "reproducibility", "invariant"]
    checks = [{"category": category, "status": "passed", "evidence": ["fixture"]} for category in required]
    checks.extend([
        {"category": "benchmark", "status": "passed", "evidence": ["reference comparison"]},
        {"category": "benchmark", "status": "failed", "evidence": ["failed tolerance check"]},
    ])
    assert derive_status({"checks": checks}) == "coupling_verified"


def test_candidate_search():
    assert any(item["id"] == "cantera" for item in list_candidates("chemical"))


def test_report_and_assessment_round_trip(record):
    report_path = create_report("workflow-fixture", None, "Linux", "x86_64", "Python 3.11")
    report_id = report_path.stem
    add_check(report_id, "metadata-review", "metadata", "passed", "Source and purpose reviewed.", ["https://example.org"])
    add_check(report_id, "license-review", "license", "passed", "License text reviewed.", ["https://example.org/license"])
    add_check(report_id, "install-test", "installation", "passed", "Fixture install test passed.", ["test log"])
    report, model_path = assess(report_id)
    assert report["model_version"] == "fixture-v1"
    assert report["resulting_status"] == "installable"
    assert json.loads(model_path.read_text(encoding="utf-8"))["compatibility"] == "installable"
    report_path.unlink(missing_ok=True)
    model_path.unlink(missing_ok=True)
