from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject

from canada_visa_diy.check_uploads import check_uploads
from canada_visa_diy.common import Blocked, digest, read_json
from canada_visa_diy.pdf_pipeline import compare, compress, inspect_pdf, merge, rotate
from canada_visa_diy.validate_translation import validate_translation
from run_demo import add_evidence, demo, replace_json, sample_page

SAMPLE = Path(__file__).resolve().parents[1] / "examples/synthetic-translation.json"


def codes(report):
    return {item["code"] for item in report["findings"]}


def test_pdf_merge_and_raw_protection(case):
    source = case / "01_Raw/sample.pdf"
    sample_page(source, "Example")
    original = digest(source)
    with pytest.raises(Blocked, match="RAW_OUTPUT_FORBIDDEN"):
        merge([source], case / "01_Raw/new.pdf")
    joined = case / "02_Processed/joined.pdf"
    assert merge([source, source], joined)["page_count"] == 2
    with pytest.raises(Blocked, match="OUTPUT_ALREADY_EXISTS"):
        merge([source], joined)
    rotated = case / "02_Processed/rotated.pdf"
    rotate(joined, rotated, 90, [2])
    assert [p["rotation"] for p in inspect_pdf(rotated)["pages"]] == [0, 90]
    assert compare(joined, rotated)["visual_differences"] == [2]
    assert inspect_pdf(source)["page_count"] == 1 and digest(source) == original


def test_compress_with_verified_raster_and_byte_limit(tmp_path):
    src, out = (tmp_path / name for name in ("source.pdf", "compressed.pdf"))
    writer = PdfWriter()
    page = writer.add_blank_page(120, 140)
    stream = DecodedStreamObject()
    stream.set_data(b"0 0 0 rg 10 10 40 40 re f\n" + b"% padding\n" * 4000)
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.write(src)
    assert not compress(src, out, 10)["ok"]
    assert not out.exists()
    result = compress(src, out, 5000)
    assert result["ok"] and result["manual_review_required"]
    assert inspect_pdf(out)["bytes"] < 5000 and compare(src, out)["ok"]


@pytest.mark.parametrize("feature", ["encrypted", "xfa", "signature", "acroform", "embedded_files"])
def test_protected_pdf_features(tmp_path, feature):
    source = tmp_path / "form.pdf"
    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    if feature == "encrypted":
        writer.encrypt("sample-test-password")
    elif feature == "embedded_files":
        writer.add_attachment("sample.txt", b"SYNTHETIC / SAMPLE")
    else:
        form = DictionaryObject()
        if feature == "xfa":
            form[NameObject("/XFA")] = DecodedStreamObject()
        else:
            field_type = "/Sig" if feature == "signature" else "/Tx"
            form[NameObject("/Fields")] = ArrayObject([DictionaryObject({NameObject("/FT"): NameObject(field_type)})])
            if feature == "signature":
                from pypdf.generic import NumberObject
                form[NameObject("/SigFlags")] = NumberObject(3)
        writer.root_object[NameObject("/AcroForm")] = form
    writer.write(source)
    assert feature in inspect_pdf(source)["features"]
    with pytest.raises(Blocked, match="SPECIAL_PDF_KEEP_ORIGINAL"):
        rotate(source, tmp_path / "out.pdf", 90)


def test_signed_tax_values_and_total():
    result = validate_translation(SAMPLE)
    assert result["ok"] and result["covered_fields"] == result["source_fields"] == 6
    assert result["certification_verified"] is False


def test_translation_mismatches(tmp_path):
    data = read_json(SAMPLE)
    page = data["pages"][0]
    page["translation"][1][1]["value"] = "3.70"
    page["translation"][0][0]["value"] = "2031-04-03"
    page["translation"][2].append({"kind": "text", "value": "Sample"})
    page["translation_order"].reverse()
    path = tmp_path / "data.json"
    import json
    path.write_text(json.dumps(data), encoding="utf-8")
    assert {"TRANSLATION_VALUE_CHANGED", "TRANSLATION_GRID_MISMATCH", "TRANSLATION_RECORD_ORDER_CHANGED",
            "TRANSLATION_TOTAL_MISMATCH"} <= codes(validate_translation(path))


def test_upload_version_size_and_translation_gate(tmp_path):
    case = tmp_path / "synthetic-case"
    demo(case)
    data = read_json(case / "State/upload_manifest.json")
    slot = data["slots"][0]
    slot.update(expected_version="sample-v2", max_bytes=30, translation_required=True, translation_pages=[2])
    replace_json(case, "upload_manifest.json", data)
    assert {"UPLOAD_TOO_LARGE", "UPLOAD_VERSION_MISMATCH", "FORMAL_TRANSLATION_EVIDENCE_REQUIRED"} <= codes(check_uploads(case))
    (case / "05_Audit/sample-check.md").write_text("SYNTHETIC / SAMPLE", encoding="utf-8")
    add_evidence(case, "translation", "05_Audit/sample-check.md", "translation_compliance")
    manifest = read_json(case / "State/evidence_manifest.json")
    manifest["evidence"]["translation"]["subject_sha256"] = slot["expected_sha256"]
    replace_json(case, "evidence_manifest.json", manifest)
    slot.update(expected_version="sample-v1", max_bytes=40000, translation_evidence="translation")
    replace_json(case, "upload_manifest.json", data)
    assert check_uploads(case)["ok"]


def test_unsafe_attachment_path(case):
    replace_json(case, "upload_manifest.json", {"slots": [{"slot": "sample", "path": "../outside.pdf"}]})
    with pytest.raises(Blocked, match="UNSAFE_CASE_PATH"):
        check_uploads(case)


def test_readme_pdf_cli(case, capsys):
    from canada_visa_diy.cli import main

    source = case / "01_Raw/sample.pdf"
    sample_page(source, "Fictional test page")
    assert main(["pdf", "inspect", str(source)]) == 0
    assert '"page_count": 1' in capsys.readouterr().out
    assert main(["pdf", "compare", str(source), str(source)]) == 0
    assert '"visual_differences": []' in capsys.readouterr().out


@pytest.mark.parametrize("recorded_flag", [None, False])
def test_upload_requires_translation_applicability(tmp_path, recorded_flag):
    case = tmp_path / "synthetic-case"
    demo(case)
    data = read_json(case / "State/upload_manifest.json")
    data["slots"][0].update(translation_required=recorded_flag, translation_basis=None)
    replace_json(case, "upload_manifest.json", data)
    assert "UPLOAD_TRANSLATION_APPLICABILITY_UNCONFIRMED" in codes(check_uploads(case))
