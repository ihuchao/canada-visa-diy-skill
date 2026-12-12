"""Evaluate the current personalized upload requirements and file revisions."""
from PIL import Image
from pypdf.errors import PyPdfError

from .application import verified_evidence
from .common import Blocked, Report, case_file, digest, read_json, require_case
from .pdf_pipeline import inspect_pdf, render_pages


def check_uploads(root):
    root = require_case(root)
    slots = read_json(case_file(root, "State/upload_manifest.json"))["slots"]
    entries = read_json(case_file(root, "State/evidence_manifest.json"))["evidence"]
    report = Report()
    sizes = []
    seen = set()
    if not slots:
        report.add("confirm", "UPLOAD_SLOTS_NOT_RECORDED")
    for index, slot in enumerate(slots):
        identifier = slot["slot"]
        if identifier in seen:
            report.add("error", "UPLOAD_SLOT_DUPLICATE", index)
        seen.add(identifier)
        if not slot.get("path"):
            if slot.get("required", True):
                report.add("confirm", "UPLOAD_MISSING", index)
            continue
        path = case_file(root, slot["path"])
        if not path.is_file():
            report.add("error", "UPLOAD_FILE_MISSING", index)
            continue
        actual_bytes = path.stat().st_size
        actual_hash = digest(path)
        sizes.append({"slot_index": index, "bytes": actual_bytes})
        if type(slot.get("max_bytes")) is not int or slot["max_bytes"] <= 0:
            report.add("confirm", "UPLOAD_LIMIT_UNCONFIRMED", index)
        elif actual_bytes > slot["max_bytes"]:
            report.add("error", "UPLOAD_TOO_LARGE", index)
        extension = path.suffix.lower()
        if extension not in slot.get("formats", []):
            report.add("error", "UPLOAD_FORMAT_NOT_ALLOWED", index)
        if not slot.get("expected_sha256") or actual_hash != slot["expected_sha256"]:
            report.add("error", "UPLOAD_VERSION_HASH_MISMATCH", index)
        if not slot.get("expected_version") or slot.get("version") != slot["expected_version"]:
            report.add("error", "UPLOAD_VERSION_MISMATCH", index)
        count = 1
        try:
            if extension == ".pdf":
                metadata = inspect_pdf(path)
                count = metadata["page_count"]
                features = set(metadata["features"])
                if not metadata["ok"] or features & {"encrypted", "embedded_files"}:
                    report.add("error", "UPLOAD_PDF_UNREADABLE_OR_UNSUPPORTED", index)
                elif features & {"xfa", "signature", "acroform"}:
                    proof = entries.get(slot.get("special_form_review"), {})
                    if (slot.get("special_form_allowed") is not True or proof.get("kind") != "special_form_review"
                            or proof.get("subject_sha256") != actual_hash or not verified_evidence(root, proof)):
                        report.add("confirm", "UPLOAD_SPECIAL_PDF_NEEDS_FORM_REVIEW", index)
                else:
                    for _ in render_pages(path, 72):
                        pass
            elif extension in {".jpg", ".jpeg", ".png", ".tif", ".tiff"}:
                with Image.open(path) as image:
                    expected = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".tif": "TIFF", ".tiff": "TIFF"}
                    if image.format != expected[extension]:
                        report.add("error", "UPLOAD_FORMAT_CONTENT_MISMATCH", index)
                    count = image.n_frames
                    for frame in range(count):
                        image.seek(frame)
                        image.load()
            else:
                report.add("confirm", "UPLOAD_FORMAT_NEEDS_MANUAL_REVIEW", index)
        except (Blocked, OSError, ValueError, RuntimeError, PyPdfError, Image.DecompressionBombError):
            report.add("error", "UPLOAD_FILE_UNREADABLE", index)

        original = set(slot.get("original_pages", []))
        translated = set(slot.get("translation_pages", []))
        if any(type(page) is not int or page < 1 or page > count for page in original | translated):
            report.add("error", "UPLOAD_PAGE_MAP_INVALID", index)
        if slot.get("original_required", True) and not original:
            report.add("confirm", "UPLOAD_ORIGINAL_PAGE_MAP_REQUIRED", index)
        if original & translated and slot.get("official_bilingual") is not True:
            report.add("error", "UPLOAD_SOURCE_TRANSLATION_PAGES_OVERLAP", index)
        translation_required = slot.get("translation_required")
        translation_basis = slot.get("translation_basis")
        if type(translation_required) is not bool or not isinstance(translation_basis, str) or not translation_basis.strip():
            report.add("confirm", "UPLOAD_TRANSLATION_APPLICABILITY_UNCONFIRMED", index)
        if translation_required is True:
            if not translated:
                report.add("confirm", "UPLOAD_TRANSLATION_PAGE_MAP_REQUIRED", index)
            proof = entries.get(slot.get("translation_evidence"), {})
            if (proof.get("kind") != "translation_compliance" or proof.get("subject_sha256") != actual_hash
                    or not verified_evidence(root, proof)):
                report.add("confirm", "FORMAL_TRANSLATION_EVIDENCE_REQUIRED", index)
        if slot.get("visual_review_sha256") != actual_hash:
            report.add("confirm", "UPLOAD_VISUAL_REVIEW_REQUIRED", index)
    return report.result(files=sizes, scope="local_preflight")
