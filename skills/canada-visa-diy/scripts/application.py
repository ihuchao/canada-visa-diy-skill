"""Evidence-backed state transitions, without network or browser writes."""
import json
import os
from tempfile import NamedTemporaryFile

from .common import Blocked, case_file, digest, read_json, require_case, utc_now

FLOW = {
    "INITIALIZED": {"EVIDENCE_COLLECTED"},
    "EVIDENCE_COLLECTED": {"DOCUMENTS_PREPARED"},
    "DOCUMENTS_PREPARED": {"READY_FOR_REVIEW"},
    "READY_FOR_REVIEW": {"SUBMITTED", "DOCUMENTS_PREPARED"},
    "SUBMITTED": {"BIL_RECEIVED", "ADDITIONAL_DOCUMENTS_REQUESTED", "DECISION_RECEIVED", "WITHDRAWN"},
    "BIL_RECEIVED": {"BIOMETRICS_APPOINTMENT_BOOKED", "ADDITIONAL_DOCUMENTS_REQUESTED", "DECISION_RECEIVED", "WITHDRAWN"},
    "BIOMETRICS_APPOINTMENT_BOOKED": {"BIOMETRICS_APPOINTMENT_BOOKED", "BIL_RECEIVED", "BIOMETRICS_COMPLETED",
                                     "ADDITIONAL_DOCUMENTS_REQUESTED", "DECISION_RECEIVED", "WITHDRAWN"},
    "BIOMETRICS_COMPLETED": {"ADDITIONAL_DOCUMENTS_REQUESTED", "DECISION_RECEIVED", "WITHDRAWN"},
    "ADDITIONAL_DOCUMENTS_REQUESTED": {"ADDITIONAL_DOCUMENTS_REQUESTED", "ADDITIONAL_DOCUMENTS_SENT",
                                       "BIL_RECEIVED", "BIOMETRICS_APPOINTMENT_BOOKED", "BIOMETRICS_COMPLETED",
                                       "DECISION_RECEIVED", "WITHDRAWN"},
    "ADDITIONAL_DOCUMENTS_SENT": {"ADDITIONAL_DOCUMENTS_REQUESTED", "BIL_RECEIVED",
                                  "BIOMETRICS_APPOINTMENT_BOOKED", "BIOMETRICS_COMPLETED",
                                  "DECISION_RECEIVED", "WITHDRAWN"},
    "DECISION_RECEIVED": {"REFUSED", "PASSPORT_REQUESTED", "VISA_ISSUED", "PASSPORT_RETURNED"},
    "PASSPORT_REQUESTED": {"PASSPORT_SENT", "REFUSED", "WITHDRAWN"},
    "PASSPORT_SENT": {"VISA_ISSUED", "PASSPORT_RETURNED", "REFUSED"},
    "VISA_ISSUED": {"PASSPORT_RETURNED"},
    "PASSPORT_RETURNED": {"VISA_ISSUED"},
    "REFUSED": set(),
    "WITHDRAWN": set(),
}

REQUIRED_KIND = {
    "EVIDENCE_COLLECTED": {"source_document"},
    "DOCUMENTS_PREPARED": {"prepared_document"},
    "READY_FOR_REVIEW": {"review_record"},
    "SUBMITTED": {"submission_confirmation"},
    "BIL_RECEIVED": {"biometric_letter", "appointment_cancellation"},
    "BIOMETRICS_APPOINTMENT_BOOKED": {"appointment_confirmation"},
    "BIOMETRICS_COMPLETED": {"biometric_completion"},
    "ADDITIONAL_DOCUMENTS_REQUESTED": {"additional_document_request"},
    "ADDITIONAL_DOCUMENTS_SENT": {"additional_document_receipt"},
    "DECISION_RECEIVED": {"decision_letter"},
    "REFUSED": {"refusal_letter"},
    "WITHDRAWN": {"withdrawal_confirmation"},
    "PASSPORT_REQUESTED": {"passport_request"},
    "PASSPORT_SENT": {"passport_dispatch"},
    "VISA_ISSUED": {"visa_issuance_evidence"},
    "PASSPORT_RETURNED": {"passport_return"},
}

PRIVATE_ACTIONS = frozenset({"authenticate", "answer_sensitive_background", "agree", "sign", "pay", "submit"})
DRAFT_ACTIONS = frozenset({"read", "fill_confirmed", "save_draft", "upload_confirmed", "review"})


def can_automate(action):
    return action in DRAFT_ACTIONS


def verified_evidence(root, entry):
    if not isinstance(entry, dict) or entry.get("verified") is not True or not entry.get("path"):
        return False
    file = case_file(root, entry["path"])
    return file.is_file() and file.stat().st_size > 0 and entry.get("sha256") == digest(file)


def load_state(root):
    root = require_case(root)
    return root, read_json(case_file(root, "State/application_state.json"))


def state_summary(root):
    root, state = load_state(root)
    evidence = read_json(case_file(root, "State/evidence_manifest.json"))["evidence"]
    valid = True
    expected_from = "INITIALIZED"
    for event in state["events"]:
        entry = evidence.get(event["evidence"], {})
        destination = event["to"]
        if (event["from"] != expected_from or destination not in FLOW.get(expected_from, set())
                or entry.get("kind") not in _event_kinds(expected_from, destination)
                or event.get("sha256") != entry.get("sha256") or not verified_evidence(root, entry)):
            valid = False
        expected_from = destination
    valid = valid and expected_from == state["stage"] and state["stage"] in FLOW
    return {"ok": valid, "stage": state["stage"], "evidence_valid": valid,
            "event_count": len(state["events"]), "synthetic": state["synthetic"]}


def _event_kinds(previous, destination):
    if destination == "BIL_RECEIVED":
        return {"appointment_cancellation"} if previous == "BIOMETRICS_APPOINTMENT_BOOKED" else {"biometric_letter"}
    return REQUIRED_KIND[destination]


def check_readiness(root):
    from .check_uploads import check_uploads
    from .validate_case import confirmed, validate_case

    facts = read_json(case_file(root, "State/case_facts.json"))
    if not all(confirmed(facts["facts"].get(key, {})) for key in ("channel", "purpose")):
        raise Blocked("REVIEW_SCOPE_UNCONFIRMED")
    if not validate_case(root)["ok"] or not check_uploads(root)["ok"]:
        raise Blocked("REVIEW_CHECKS_INCOMPLETE")


def advance(root, stage, evidence_id):
    root = require_case(root)
    lock = case_file(root, "State/.transition.lock")
    try:
        handle = lock.open("x")
    except FileExistsError as error:
        raise Blocked("STATE_BUSY") from error
    temporary = None
    try:
        with handle:
            root, state = load_state(root)
            if not state_summary(root)["ok"]:
                raise Blocked("STATE_EVIDENCE_INVALID")
            before = state["stage"]
            if stage not in FLOW[before]:
                raise Blocked("INVALID_STAGE_TRANSITION")
            entries = read_json(case_file(root, "State/evidence_manifest.json"))["evidence"]
            evidence = entries.get(evidence_id, {})
            if evidence.get("kind") not in _event_kinds(before, stage):
                raise Blocked("STAGE_EVIDENCE_KIND_REQUIRED")
            if not verified_evidence(root, evidence):
                raise Blocked("STAGE_EVIDENCE_NOT_VERIFIED")
            if stage == before and state["events"][-1]["sha256"] == evidence["sha256"]:
                raise Blocked("NEW_APPOINTMENT_EVIDENCE_REQUIRED")

            if stage == "READY_FOR_REVIEW":
                check_readiness(root)

            now = utc_now()
            state["events"].append({"from": before, "to": stage, "evidence": evidence_id,
                                    "sha256": evidence["sha256"], "at": now})
            state.update(stage=stage, updated_at=now)
            target = case_file(root, "State/application_state.json")
            with NamedTemporaryFile("w", dir=target.parent, encoding="utf-8", delete=False) as stream:
                temporary = stream.name
                json.dump(state, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            os.replace(temporary, target)
            temporary = None
    finally:
        if temporary:
            os.unlink(temporary)
        lock.unlink()
    return state_summary(root)
