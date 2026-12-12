"""Local PDF inspection and non-destructive transformations."""
import hashlib
import io
from pathlib import Path

import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError

from .common import Blocked, output_path


def flags(reader):
    if reader.is_encrypted:
        return {"encrypted"}
    root = reader.root_object
    form = root.get("/AcroForm")
    form = form.get_object() if form is not None else None
    result = set()
    if form is not None:
        if "/XFA" in form:
            result.add("xfa")
        if form.get("/Fields"):
            result.add("acroform")
        if form.get("/SigFlags", 0):
            result.add("signature")
    if "/Perms" in root or "/DSS" in root:
        result.add("signature")
    if any(field.get("/FT") == "/Sig" for field in (reader.get_fields() or {}).values()):
        result.add("signature")
    if reader.attachments or "/Collection" in root or "/AF" in root:
        result.add("embedded_files")
    return result


def pdf(source):
    try:
        return PdfReader(source)
    except (PyPdfError, ValueError, OSError, TypeError) as error:
        raise Blocked("PDF_UNREADABLE") from error


def inspect_pdf(path):
    reader = pdf(path)
    features = flags(reader)
    pages = []
    if "encrypted" not in features:
        for page in reader.pages:
            pages.append({"width_pt": float(page.mediabox.width),
                          "height_pt": float(page.mediabox.height), "rotation": page.rotation,
                          "has_text": bool(page.extract_text().strip())})
    return {"ok": len(pages) > 0, "bytes": Path(path).stat().st_size,
            "features": sorted(features), "page_count": len(pages), "pages": pages}


def editable(source):
    reader = pdf(source)
    if flags(reader):
        raise Blocked("SPECIAL_PDF_KEEP_ORIGINAL")
    if not reader.pages:
        raise Blocked("PDF_EMPTY")
    return reader


def publish(destination, content):
    path = output_path(destination)
    with path.open("xb") as handle:
        try:
            handle.write(content)
        except OSError:
            handle.close()
            path.unlink()
            raise


def encoded(writer):
    stream = io.BytesIO()
    writer.write(stream)
    return stream.getvalue()


def merge(inputs, destination):
    if not inputs:
        raise Blocked("PDF_INPUT_REQUIRED")
    writer = PdfWriter()
    for path in inputs:
        writer.append(editable(path), import_outline=False)
    publish(destination, encoded(writer))
    return {"ok": True, "page_count": len(writer.pages)}


def rotate(source, destination, degrees, pages=None):
    if degrees not in (90, 180, 270):
        raise Blocked("INVALID_ROTATION")
    writer = PdfWriter(clone_from=editable(source))
    indexes = list(range(1, len(writer.pages) + 1)) if pages is None else pages
    if not indexes or len(indexes) != len(set(indexes)) or any(i < 1 or i > len(writer.pages) for i in indexes):
        raise Blocked("INVALID_PAGE_SELECTION")
    for index in indexes:
        writer.pages[index - 1].rotate(degrees)
    publish(destination, encoded(writer))
    return {"ok": True, "rotated_page_count": len(indexes)}


def render_pages(source, dpi):
    if type(dpi) is not int or not 36 <= dpi <= 400:
        raise Blocked("INVALID_RENDER_DPI")
    content = source if isinstance(source, bytes) else Path(source)
    try:
        with pdfium.PdfDocument(content) as document:
            if not len(document):
                raise Blocked("PDF_EMPTY")
            for index in range(len(document)):
                page = document[index]
                try:
                    width, height = page.get_size()
                    if width <= 0 or height <= 0 or width * height * (dpi / 72) ** 2 > 50_000_000:
                        raise Blocked("PDF_RENDER_PAGE_TOO_LARGE")
                    bitmap = page.render(scale=dpi / 72)
                    try:
                        yield bitmap.to_pil().convert("RGB")
                    finally:
                        bitmap.close()
                finally:
                    page.close()
    except pdfium.PdfiumError as error:
        raise Blocked("PDF_RENDER_FAILED") from error


def render(source, destination, dpi=150):
    directory = output_path(destination)
    directory.mkdir()
    count = 0
    for count, image in enumerate(render_pages(source, dpi), 1):
        with (directory / f"page-{count:04d}.png").open("xb") as handle:
            image.save(handle, format="PNG")
    return {"ok": True, "page_count": count, "dpi": dpi, "manual_review_required": True}


def raster_hashes(source, dpi):
    return [(image.size, hashlib.sha256(image.tobytes()).digest()) for image in render_pages(source, dpi)]


def text_and_geometry(source):
    reader = pdf(io.BytesIO(source) if isinstance(source, bytes) else source)
    return [(page.extract_text(), tuple(page.mediabox), tuple(page.cropbox), page.rotation) for page in reader.pages]


def compare(original, candidate, dpi=150):
    first, second = raster_hashes(original, dpi), raster_hashes(candidate, dpi)
    differences = [index + 1 for index, (left, right) in enumerate(zip(first, second)) if left != right]
    differences.extend(range(min(len(first), len(second)) + 1, max(len(first), len(second)) + 1))
    text_same = text_and_geometry(original) == text_and_geometry(candidate)
    return {"ok": not differences and text_same, "page_counts": [len(first), len(second)],
            "visual_differences": differences, "text_geometry_equal": text_same,
            "dpi": dpi, "manual_review_required": True}


def compress(source, destination, max_bytes):
    if type(max_bytes) is not int or max_bytes <= 0:
        raise Blocked("INVALID_SIZE_LIMIT")
    reader = editable(source)
    original = Path(source).read_bytes()
    if len(original) <= max_bytes:
        result = original
    else:
        writer = PdfWriter(clone_from=reader)
        for page in writer.pages:
            page.compress_content_streams(level=9)
        writer.compress_identical_objects()
        result = encoded(writer)
    if len(result) > max_bytes:
        return {"ok": False, "code": "LOSSLESS_TARGET_NOT_MET", "before_bytes": len(original),
                "candidate_bytes": len(result), "max_bytes": max_bytes}
    check = compare(original, result, dpi=200)
    if not check["ok"]:
        raise Blocked("PDF_LOSSLESS_COMPARISON_FAILED")
    publish(destination, result)
    return {**check, "before_bytes": len(original), "after_bytes": len(result), "max_bytes": max_bytes}
