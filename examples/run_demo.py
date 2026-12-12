"""SYNTHETIC / SAMPLE. Create an isolated case with a structured local portal mock."""
import json
from pathlib import Path
import sys

from pypdf import PdfWriter

from canada_visa_diy.application import advance, can_automate, state_summary
from canada_visa_diy.check_uploads import check_uploads
from canada_visa_diy.common import digest, read_json, utc_now
from canada_visa_diy.init_case import init_case
from canada_visa_diy.pdf_pipeline import merge, render
from canada_visa_diy.validate_case import confirmed, validate_case
from canada_visa_diy.validate_translation import validate_translation


def replace_json(root, name, value):
    (root / "State" / name).write_text(json.dumps(value, indent=2), encoding="utf-8")


def add_evidence(root, key, path, kind):
    manifest = read_json(root / "State/evidence_manifest.json")
    manifest["evidence"][key] = {"path": path, "kind": kind, "verified": True, "sha256": digest(root / path)}
    replace_json(root, "evidence_manifest.json", manifest)


def sample_page(path, description):
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(300, 250)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
    })
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 11 Tf 20 200 Td (SYNTHETIC / SAMPLE) Tj 0 -24 Td ({description}) Tj ET".encode("ascii"))
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.write(path)


def demo(root):
    root = Path(root)
    init_case(root, synthetic=True)
    raw = "01_Raw/sample.pdf"
    sample_page(root / raw, "Fictional source material, no official status")
    add_evidence(root, "sample", raw, "source_document")
    advance(root, "EVIDENCE_COLLECTED", "sample")
    facts = read_json(root / "State/case_facts.json")
    values = {"channel": "PORTAL_NEW", "adult": True, "first_ircc_application": True,
              "applying_alone": True, "no_representative": True, "purpose": "Tourism",
              "applicant_name": "Sample Applicant"}
    facts["required_fields"] = list(values)
    facts["facts"] = {key: {"value": value, "status": "USER_CONFIRMED", "evidence": "sample",
                             "locator": "p. 1", "user_confirmed": True, "updated_at": utc_now()}
                      for key, value in values.items()}
    facts["timeline"] = {"window": {"from": "2031-01", "to": "2031-06"},
                         "periods": [{"kind": "study", "from": "2031-01", "to": "ONGOING",
                                      "evidence": "sample"},
                                     {"kind": "research_assistance", "from": "2031-02", "to": "2031-04",
                                      "evidence": "sample"}]}
    facts["funds"] = {"assets": [{"economic_id": "sample-asset", "amount": "4720.50", "currency": "CAD",
                                "as_of": "2031-01-01", "evidence": "sample", "count": True,
                                "available_for_trip": True}],
                      "declared_available": {"amount": "2300.00", "currency": "CAD"},
                      "budget": {"amount": "980.00", "currency": "CAD"}}
    replace_json(root, "case_facts.json", facts)
    if not validate_case(root)["ok"]:
        raise RuntimeError("Synthetic facts did not validate")
    if not validate_translation(Path(__file__).with_name("synthetic-translation.json"))["ok"]:
        raise RuntimeError("Synthetic translation did not validate")

    prepared = "03_Upload/sample-packet.pdf"
    second = "02_Processed/sample-index.pdf"
    sample_page(root / second, "Fictional attachment index")
    merge([root / raw, root / second], root / prepared)
    render(root / prepared, root / "05_Audit/synthetic-render")
    add_evidence(root, "packet", prepared, "prepared_document")
    advance(root, "DOCUMENTS_PREPARED", "packet")
    pdf_hash = digest(root / prepared)
    replace_json(root, "upload_manifest.json", {"schema_version": 1, "slots": [{
        "slot": "Synthetic attachment", "path": prepared, "max_bytes": 40000, "formats": [".pdf"],
        "version": "sample-v1", "expected_version": "sample-v1", "expected_sha256": pdf_hash,
        "original_pages": [1], "visual_review_sha256": pdf_hash,
        "translation_required": False, "translation_basis": "Synthetic source page is already in English.",
    }]})
    if not check_uploads(root)["ok"]:
        raise RuntimeError("Synthetic attachments did not validate")

    portal = read_json(Path(__file__).with_name("synthetic-portal.json"))
    if portal["channel"] != values["channel"] or any(can_automate(action) for action in portal["handoff"]):
        raise RuntimeError("Synthetic portal handoff invalid")
    saved = {}
    for label, field in portal["fields"].items():
        candidate = facts["facts"].get(field["fact"], {})
        if field["editable"] and confirmed(candidate):
            saved[label] = candidate["value"]
    review = "05_Audit/mock-review.json"
    (root / review).write_text(json.dumps({
        "label": portal["label"], "screen": portal["next_screen"], "saved": saved,
        "attachment_sha256": pdf_hash, "human_steps": portal["handoff"],
    }, indent=2), encoding="utf-8")
    add_evidence(root, "review", review, "review_record")
    advance(root, "READY_FOR_REVIEW", "review")
    return state_summary(root)


if __name__ == "__main__":
    print(json.dumps(demo(Path(sys.argv[1])), sort_keys=True))
