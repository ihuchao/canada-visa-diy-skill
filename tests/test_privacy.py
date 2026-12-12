from io import BytesIO
import subprocess
from zipfile import ZipFile

from pypdf import PdfWriter

from canada_visa_diy.audit_pii import audit


def run_git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True)


def codes(report):
    return {item["code"] for item in report["findings"]}


def test_audit_pdf_metadata_office_zip_and_binary(tmp_path):
    writer = PdfWriter()
    writer.add_blank_page(80, 80)
    marker = "SAMPLE" + "-RESTRICTED"
    writer.add_metadata({"/Title": marker})
    pdf = BytesIO()
    writer.write(pdf)
    office = BytesIO()
    with ZipFile(office, "w") as archive:
        archive.writestr("word/document.xml", f"<text>{marker}</text>")
        archive.writestr("word/media/picture.png", b"unreviewed synthetic media")
    with ZipFile(tmp_path / "package.zip", "w") as outer:
        outer.writestr("book.pdf", pdf.getvalue())
        outer.writestr("book.docx", office.getvalue())
    blacklist = tmp_path.parent / "terms.txt"
    blacklist.write_text(marker, encoding="utf-8")
    result = audit(tmp_path, blacklist=blacklist)
    assert {"PDF_VISUAL_AND_HIDDEN_DATA_REVIEW", "ARCHIVE_OR_OFFICE_REVIEW",
            "VISUAL_ASSET_REVIEW", "CUSTOM_BLACKLIST_MATCH"} <= codes(result)
    assert marker not in str(result)


def test_audit_staged_history_and_metadata(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    run_git(root, "init", "-q")
    run_git(root, "config", "user.name", "Synthetic Tester")
    run_git(root, "config", "user.email", "ci@example.invalid")
    path = root / "sample.md"
    path.write_text("SYNTHETIC / SAMPLE", encoding="utf-8")
    run_git(root, "add", "sample.md")
    run_git(root, "commit", "-qm", "safe sample")
    allowlist = tmp_path / "allowlist.txt"
    allowlist.write_text("sample.md\n", encoding="utf-8")
    assert audit(root, "index", allowlist)["ok"]
    assert audit(root, "history", allowlist)["ok"]
    synthetic_phone = "139" + "0" * 8
    path.write_text(synthetic_phone, encoding="utf-8")
    run_git(root, "add", "sample.md")
    assert "PHONE_CANDIDATE" in codes(audit(root, "index", allowlist))
    run_git(root, "commit", "-qm", "bad fixture")
    path.write_text("SYNTHETIC / SAMPLE", encoding="utf-8")
    run_git(root, "add", "sample.md")
    run_git(root, "commit", "-qm", "remove bad fixture")
    assert audit(root, "index", allowlist)["ok"]
    assert "PHONE_CANDIDATE" in codes(audit(root, "history", allowlist))


def test_audit_requires_exact_allowlist(tmp_path):
    (tmp_path / "allow.md").write_text("sample.md\n", encoding="utf-8")
    (tmp_path / "sample.md").write_text("SYNTHETIC / SAMPLE", encoding="utf-8")
    result = audit(tmp_path, allowlist=tmp_path / "allow.md")
    assert "FILE_OUTSIDE_PUBLIC_ALLOWLIST" in codes(result)
