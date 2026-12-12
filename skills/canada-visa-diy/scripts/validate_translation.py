"""Compare transcribed source and translated cells. This is not OCR or certification."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from .common import Blocked, Report, read_json

IMMUTABLE = {"date", "number", "money", "identifier", "blank"}
MARKS = {"ILLEGIBLE", "PARTIALLY_ILLEGIBLE"}
ADAPTERS = {"bank", "tax", "household", "identity", "social_insurance"}


def typed(value, kind):
    if kind == "blank":
        return "" if value in ("", None) else value
    if not isinstance(value, str) or not value.strip():
        raise ValueError
    if kind == "date":
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError
        return date.fromisoformat(value)
    if kind in {"number", "money"}:
        if not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", value):
            raise ValueError
        return Decimal(value)
    return value


def validate_translation(path):
    book = read_json(path)
    if book.get("adapter") not in ADAPTERS:
        raise Blocked("TRANSLATION_ADAPTER_UNKNOWN")
    if book.get("label") != "WORKING TRANSLATION":
        raise Blocked("WORKING_TRANSLATION_LABEL_REQUIRED")
    report = Report()
    total_fields = covered = 0
    settlement = {}
    pages = book["pages"]
    if not pages:
        report.add("error", "TRANSLATION_NO_PAGES")
    for page_number, page in enumerate(pages, 1):
        source, target = page["source"], page["translation"]
        shape = [page["rows"], page["columns"]]
        if shape[0] <= 0 or shape[1] <= 0 or any(
            len(grid) != shape[0] or any(len(row) != shape[1] for row in grid) for grid in (source, target)
        ):
            report.add("error", "TRANSLATION_GRID_MISMATCH", page_number)
        if page.get("source_spans", []) != page.get("translation_spans", []):
            report.add("error", "TRANSLATION_CELL_SPANS_CHANGED", page_number)
        if page.get("source_order", []) != page.get("translation_order", []):
            report.add("error", "TRANSLATION_RECORD_ORDER_CHANGED", page_number)
        for row_index, row in enumerate(source):
            for col_index, cell in enumerate(row):
                total_fields += 1
                loc = [page_number, row_index + 1, col_index + 1]
                if row_index >= len(target) or col_index >= len(target[row_index]):
                    report.add("error", "TRANSLATION_CELL_MISSING", loc)
                    continue
                translated = target[row_index][col_index]
                value, new_value = cell["value"], translated["value"]
                kind = cell["kind"]
                if translated.get("kind") != kind or kind not in IMMUTABLE | {"text"}:
                    report.add("error", "TRANSLATION_CELL_KIND_CHANGED", loc)
                    continue
                mark = cell.get("certainty")
                if mark in MARKS:
                    if translated.get("certainty") != mark or (mark == "ILLEGIBLE" and new_value not in ("", None)):
                        report.add("error", "UNREADABLE_CELL_MARKER_CHANGED", loc)
                    elif mark == "PARTIALLY_ILLEGIBLE" and kind in IMMUTABLE and value != new_value:
                        report.add("error", "READABLE_FRAGMENT_CHANGED", loc)
                    else:
                        covered += 1
                        report.add("confirm", "UNREADABLE_SOURCE_CELL", loc)
                    continue
                if translated.get("certainty") not in (None, ""):
                    report.add("error", "TRANSLATION_FALSE_UNREADABLE_MARKER", loc)
                    continue
                try:
                    first, second = typed(value, kind), typed(new_value, kind)
                    same_currency = cell.get("currency") == translated.get("currency")
                    currency_valid = kind != "money" or re.fullmatch(r"[A-Z]{3}", cell.get("currency", ""))
                    if (kind in IMMUTABLE and first != second) or not same_currency or not currency_valid:
                        report.add("error", "TRANSLATION_VALUE_CHANGED", loc)
                    else:
                        covered += 1
                    if kind == "money":
                        settlement[tuple(loc)] = (first, second, cell["currency"])
                except (ValueError, TypeError, InvalidOperation):
                    report.add("error", "TRANSLATION_TYPED_VALUE_INVALID", loc)
    for group in book.get("totals", []):
        try:
            members = [settlement[tuple(loc)] for loc in group["items"]]
            total = settlement[tuple(group["total"])]
            if (not members or len({tuple(loc) for loc in group["items"]}) != len(members)
                    or group["total"] in group["items"]
                    or any(entry[2] != total[2] for entry in members)
                    or any(sum(entry[side] for entry in members) != total[side] for side in (0, 1))):
                report.add("error", "TRANSLATION_TOTAL_MISMATCH")
        except KeyError:
            report.add("error", "TRANSLATION_TOTAL_CELL_MISSING")
    return report.result(label=book["label"], covered_fields=covered, source_fields=total_fields,
                         certification_verified=False)
