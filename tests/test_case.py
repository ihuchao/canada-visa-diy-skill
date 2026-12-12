from pathlib import Path
import subprocess

import pytest

from canada_visa_diy.application import advance, can_automate, state_summary
from canada_visa_diy.common import Blocked, digest, read_json, utc_now
from canada_visa_diy.init_case import init_case
from canada_visa_diy.validate_case import validate_case
from run_demo import add_evidence, demo, replace_json


def codes(report):
    return {item["code"] for item in report["findings"]}


def confirmed(value):
    return {"value": value, "status": "USER_CONFIRMED", "user_confirmed": True,
            "locator": None, "evidence": None, "updated_at": utc_now()}


def test_initializes_and_protects_state(case):
    assert len(list((case / "State").iterdir())) == 5
    snapshot = digest(case / "State/application_state.json")
    with pytest.raises(Blocked, match="CASE_DESTINATION_ALREADY_EXISTS"):
        init_case(case)
    assert digest(case / "State/application_state.json") == snapshot
    assert state_summary(case)["stage"] == "INITIALIZED"


def test_refuses_git_worktree_even_before_first_commit(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    with pytest.raises(Blocked, match="CASE_INSIDE_GIT"):
        init_case(tmp_path / "new" / "case")


def test_activity_gaps_and_conflicts(case):
    data = read_json(case / "State/case_facts.json")
    (case / "01_Raw/sample.md").write_text("SYNTHETIC / SAMPLE", encoding="utf-8")
    add_evidence(case, "source", "01_Raw/sample.md", "source_document")
    data["timeline"] = {"window": {"from": "2031-01", "to": "2031-07"}, "periods": [
        {"kind": "study", "from": "2031-01", "to": "2031-04", "evidence": "source"},
        {"kind": "unemployed", "from": "2031-02", "to": "2031-04", "evidence": "source"},
        {"kind": "research_assistance", "from": "2031-02", "to": "2031-03", "evidence": "source"},
    ]}
    data["consistency_groups"] = [["applicant_name", "travel_document_name"]]
    data["facts"] = {"applicant_name": confirmed("Sample Applicant"), "travel_document_name": confirmed("Demo Person")}
    replace_json(case, "case_facts.json", data)
    findings = validate_case(case)
    assert {"ACTIVITY_OVERLAP_REVIEW", "ACTIVITY_MONTH_GAPS", "FIELD_VALUES_INCONSISTENT"} <= codes(findings)
    assert next(f["item"] for f in findings["findings"] if f["code"] == "ACTIVITY_MONTH_GAPS") == [
        "2031-05", "2031-06", "2031-07"]


def test_compatible_study_and_research_and_handover(tmp_path):
    case = tmp_path / "synthetic-case"
    assert demo(case)["ok"]
    assert validate_case(case)["ok"]
    data = read_json(case / "State/case_facts.json")
    data["timeline"]["periods"].append(
        {"kind": "unemployed", "from": "2031-01", "to": "2031-01", "evidence": "sample"}
    )
    replace_json(case, "case_facts.json", data)
    assert validate_case(case)["ok"]


def test_double_counted_funds_and_real_leave_conflict(case):
    data = read_json(case / "State/case_facts.json")
    data["facts"] = {"travel_start": confirmed("2031-05-10"), "travel_end": confirmed("2031-05-16"),
                     "arrive_home": confirmed("2031-05-17"), "leave_end": confirmed("2031-05-16")}
    asset = {"economic_id": "same-holding", "amount": "90.04", "currency": "CAD",
             "as_of": "2031-01-01", "evidence": "missing", "count": True}
    data["funds"]["assets"] = [asset, asset]
    replace_json(case, "case_facts.json", data)
    result = validate_case(case)
    assert {"FUND_DUPLICATE_ECONOMIC_ASSET", "TRAVEL_OUTSIDE_RECORDED_LEAVE"} <= codes(result)
    assert result["funds_totals_by_currency"] == {}


def test_new_portal_and_event_channel_mismatch(case):
    data = read_json(case / "State/case_facts.json")
    data["facts"] = {"channel": confirmed("PORTAL_NEW"), "first_ircc_application": confirmed(False),
                     "event_required_channel": confirmed("SECURE_ACCOUNT"), "event_registered": confirmed(True)}
    replace_json(case, "case_facts.json", data)
    assert {"NEW_PORTAL_ELIGIBILITY_MISMATCH", "NEW_PORTAL_ELIGIBILITY_UNCONFIRMED",
            "EVENT_CHANNEL_MISMATCH", "REGISTERED_EVENT_CODE_UNCONFIRMED"} <= codes(validate_case(case))


def test_submission_requires_verified_kind_and_matching_hash(tmp_path):
    root = tmp_path / "synthetic-case"
    demo(root)
    with pytest.raises(Blocked, match="STAGE_EVIDENCE_KIND_REQUIRED"):
        advance(root, "SUBMITTED", "review")
    p = root / "04_Receipts/sample-event.md"
    p.write_text("SYNTHETIC / SAMPLE receipt", encoding="utf-8")
    add_evidence(root, "receipt", "04_Receipts/sample-event.md", "submission_confirmation")
    p.write_text("SYNTHETIC / SAMPLE changed", encoding="utf-8")
    with pytest.raises(Blocked, match="STAGE_EVIDENCE_NOT_VERIFIED"):
        advance(root, "SUBMITTED", "receipt")
    assert state_summary(root)["stage"] == "READY_FOR_REVIEW"


def test_reschedule_and_refusal(tmp_path):
    root = tmp_path / "synthetic-case"
    demo(root)
    steps = [
        ("SUBMITTED", "submission_confirmation"),
        ("BIL_RECEIVED", "biometric_letter"),
        ("BIOMETRICS_APPOINTMENT_BOOKED", "appointment_confirmation"),
        ("BIOMETRICS_APPOINTMENT_BOOKED", "appointment_confirmation"),
        ("BIL_RECEIVED", "appointment_cancellation"),
        ("ADDITIONAL_DOCUMENTS_REQUESTED", "additional_document_request"),
        ("DECISION_RECEIVED", "decision_letter"),
        ("REFUSED", "refusal_letter"),
    ]
    for i, (stage, kind) in enumerate(steps):
        path = f"04_Receipts/sample-{i}.md"
        (root / path).write_text(f"SYNTHETIC / SAMPLE {i}", encoding="utf-8")
        add_evidence(root, str(i), path, kind)
        assert advance(root, stage, str(i))["stage"] == stage
    assert state_summary(root)["ok"]
    (root / path).unlink()
    assert not state_summary(root)["ok"]


@pytest.mark.parametrize("action", ["sign", "pay", "submit", "agree", "authenticate", "answer_sensitive_background"])
def test_protected_actions_require_human(action):
    assert not can_automate(action)


def test_synthetic_end_to_end(tmp_path):
    root = tmp_path / "synthetic-case"
    result = demo(root)
    assert result == state_summary(root)
    assert result["ok"] and result["stage"] == "READY_FOR_REVIEW"
    review = read_json(root / "05_Audit/mock-review.json")
    assert review["saved"] == {"demo.purpose": "Tourism", "demo.name": "Sample Applicant"}
    assert set(review["human_steps"]) == {"agree", "submit", "sign", "pay"}
    assert (root / "05_Audit/synthetic-render/page-0002.png").is_file()
