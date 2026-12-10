"""Evidence-gated compatibility assessment workflow."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from .validation import validate_document

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "registry" / "records"
REPORTS = ROOT / "registry" / "reports"
CATALOG = ROOT / "registry" / "catalog" / "candidates.json"

# A status is earned only when every required gate has passed.
GATES = {
    "metadata_only": {"metadata"},
    "installable": {"metadata", "license", "installation"},
    "interface_verified": {"metadata", "license", "installation", "interface"},
    "data_exchange_verified": {"metadata", "license", "installation", "interface", "schema", "units", "coordinates", "time", "serialization", "transport", "exchange"},
    "coupling_verified": {"metadata", "license", "installation", "interface", "schema", "units", "coordinates", "time", "serialization", "transport", "exchange", "coupling"},
    "scientifically_validated": {"metadata", "license", "installation", "interface", "schema", "units", "coordinates", "time", "serialization", "transport", "exchange", "coupling", "reproducibility", "invariant", "benchmark"},
}
BLOCKING_CATEGORIES = {"license", "installation", "platform", "interface", "schema", "units", "coordinates", "time", "transport", "exchange", "coupling"}


def _read(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def _write(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def safe_id(value: str) -> str:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", value):
        raise ValueError("IDs must use lowercase letters, digits, dots, underscores, or hyphens.")
    return value


def list_candidates(query: str = "") -> list[dict[str, Any]]:
    catalog = _read(CATALOG)
    needle = query.casefold()
    return [item for item in catalog["candidates"]
            if not needle or needle in item["id"].casefold()
            or needle in item["name"].casefold()
            or needle in item["domain"].casefold()]


def validate_registry() -> list[str]:
    errors: list[str] = []
    records = {path.stem: _read(path) for path in sorted(RECORDS.glob("*.json"))}
    reports = {path.stem: _read(path) for path in sorted(REPORTS.glob("*.json"))}

    for model_id, record in records.items():
        for error in validate_document(record, "model.schema.json"):
            errors.append(f"registry/records/{model_id}.json: {error}")
        report_id = record.get("assessment", {}).get("report_id")
        if report_id:
            report = reports.get(report_id)
            if report is None:
                errors.append(f"registry/records/{model_id}.json: linked report '{report_id}' does not exist")
            elif report.get("model_id") != model_id:
                errors.append(f"registry/records/{model_id}.json: linked report belongs to '{report.get('model_id')}'")
            elif report.get("resulting_status") != record.get("compatibility"):
                errors.append(f"registry/records/{model_id}.json: compatibility does not match linked report")

    for report_id, report in reports.items():
        report_errors = validate_document(report, "compatibility-report.schema.json")
        for error in report_errors:
            errors.append(f"registry/reports/{report_id}.json: {error}")
        if not report_errors and report.get("resulting_status") != derive_status(report):
            errors.append(f"registry/reports/{report_id}.json: resulting_status is not supported by recorded checks")
        if report.get("model_id") not in records:
            errors.append(f"registry/reports/{report_id}.json: model record '{report.get('model_id')}' does not exist")
    return errors


def create_report(model_id: str, model_version: str | None, os_name: str,
                  architecture: str, runtime: str = "") -> Path:
    model_id = safe_id(model_id)
    record_path = RECORDS / f"{model_id}.json"
    if not record_path.exists():
        raise FileNotFoundError(f"No registry record exists for '{model_id}'.")
    model_record = _read(record_path)
    if model_version is None:
        model_version = model_record.get("version")
    if not os_name.strip() or not architecture.strip():
        raise ValueError("OS and architecture must be recorded; do not leave the environment ambiguous.")
    report_id = safe_id(f"{model_id}-{date.today().isoformat()}")
    path = REPORTS / f"{report_id}.json"
    if path.exists():
        raise FileExistsError(f"Report already exists: {path}")
    report = {
        "report_id": report_id,
        "model_id": model_id,
        "model_version": model_version,
        "assessment_date": date.today().isoformat(),
        "environment": {"os": os_name, "architecture": architecture, "runtime": runtime},
        "checks": [],
        "resulting_status": "not_assessed",
        "limitations": [],
        "notes": "Template only. No compatibility claim is made until evidence-backed checks are recorded."
    }
    errors = validate_document(report, "compatibility-report.schema.json")
    if errors:
        raise ValueError("Generated report is invalid: " + "; ".join(errors))
    _write(path, report)
    return path


def add_check(report_id: str, check_id: str, category: str, status: str,
              summary: str, evidence: list[str] | None = None) -> dict[str, Any]:
    report_id = safe_id(report_id)
    path = REPORTS / f"{report_id}.json"
    report = _read(path)
    if any(item["check_id"] == check_id for item in report["checks"]):
        raise ValueError(f"Check ID already exists: {check_id}")
    check = {"check_id": safe_id(check_id), "category": category, "status": status,
             "summary": summary, "evidence": evidence or []}
    report["checks"].append(check)
    report["resulting_status"] = derive_status(report)
    errors = validate_document(report, "compatibility-report.schema.json")
    if errors:
        raise ValueError("Check would make report invalid: " + "; ".join(errors))
    _write(path, report)
    return report


def derive_status(report: dict[str, Any]) -> str:
    checks = report.get("checks", [])
    if not checks:
        return "not_assessed"
    # A recorded hard blocker prevents a higher status. A failed benchmark is
    # not automatically a software blocker; it limits scientific validation.
    if any(c["status"] in {"failed", "blocked"} and c["category"] in BLOCKING_CATEGORIES for c in checks):
        return "blocked"
    failed_categories = {c["category"] for c in checks if c["status"] in {"failed", "blocked"}}
    passed = {
        c["category"] for c in checks
        if c["status"] == "passed" and c.get("evidence")
    }
    explicitly_not_applicable = {
        c["category"] for c in checks
        if c["status"] == "not_applicable" and c.get("summary") and c.get("evidence")
    }
    passed = (passed | explicitly_not_applicable) - failed_categories
    result = "not_assessed"
    for status, required in GATES.items():
        if required <= passed:
            result = status
    return result


def assess(report_id: str) -> tuple[dict[str, Any], Path]:
    report_id = safe_id(report_id)
    report_path = REPORTS / f"{report_id}.json"
    report = _read(report_path)
    report["resulting_status"] = derive_status(report)
    errors = validate_document(report, "compatibility-report.schema.json")
    if errors:
        raise ValueError("Report is invalid: " + "; ".join(errors))
    model_path = RECORDS / f"{safe_id(report['model_id'])}.json"
    model = _read(model_path)
    model["compatibility"] = report["resulting_status"]
    previous_assessment = model.get("assessment", {})
    prior_evidence = previous_assessment.get("evidence", [])
    prior_limitations = previous_assessment.get("limitations", [])
    model["assessment"] = {
        "date": report["assessment_date"],
        "assessor": "Model of Reality assessment workflow",
        "environment": f"{report['environment']['os']} / {report['environment']['architecture']}",
        "evidence": list(dict.fromkeys(prior_evidence + [f"Report: registry/reports/{report_path.name}"])),
        "limitations": list(dict.fromkeys(prior_limitations + report.get("limitations", []))),
        "report_id": report["report_id"],
    }
    model_errors = validate_document(model, "model.schema.json")
    if model_errors:
        raise ValueError("Updated model record is invalid: " + "; ".join(model_errors))
    _write(report_path, report)
    _write(model_path, model)
    return report, model_path
