"""Check explicit case facts and recorded requirements."""
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from itertools import combinations
from pathlib import Path
import unicodedata

from jsonschema import Draft202012Validator, FormatChecker

from .application import verified_evidence
from .common import Report, case_file, read_json, require_case


def month(value):
    year, part = map(int, value.split("-"))
    return year * 12 + part - 1


def confirmed(record):
    return (record.get("status") in {"VERIFIED", "USER_CONFIRMED"}
            and record.get("user_confirmed") is True
            and record.get("value") not in (None, "", "UNKNOWN", "NEEDS_CONFIRMATION"))


def canonical(value):
    if isinstance(value, str):
        return " ".join(unicodedata.normalize("NFKC", value).split()).casefold()
    return value


def check_timeline(timeline, verify, report):
    if timeline["window"] is None:
        report.add("warning", "TIMELINE_WINDOW_UNSPECIFIED")
        return
    lower, upper = (month(timeline["window"][key]) for key in ("from", "to"))
    if upper < lower or upper - lower > 1200:
        report.add("error", "TIMELINE_WINDOW_INVALID")
        return
    covered = set()
    effective = []
    for index, period in enumerate(timeline["periods"]):
        start = month(period["from"])
        end = upper if period["to"] == "ONGOING" else month(period["to"])
        if not verify(period["evidence"]):
            report.add("confirm", "ACTIVITY_EVIDENCE_UNVERIFIED", index)
        if start > end:
            report.add("error", "ACTIVITY_DATES_REVERSED", index)
            continue
        covered.update(range(max(start, lower), min(end, upper) + 1))
        effective.append((index, start, end, period))
    for left, right in combinations(effective, 2):
        first, second = left[3], right[3]
        overlap = min(left[2], right[2]) - max(left[1], right[1]) + 1
        kinds = {first["kind"], second["kind"]}
        two_full_time = first.get("full_time") is True and second.get("full_time") is True
        if overlap > 1 and ("unemployed" in kinds or (two_full_time and kinds <= {"study", "school", "employment"})):
            report.add("confirm", "ACTIVITY_OVERLAP_REVIEW", [left[0], right[0]])
    gaps = sorted(set(range(lower, upper + 1)) - covered)
    if gaps:
        report.add("error", "ACTIVITY_MONTH_GAPS", [f"{i // 12:04d}-{i % 12 + 1:02d}" for i in gaps])


def check_funds(funds, verify, report):
    counted = Counter()
    totals = defaultdict(Decimal)
    available = defaultdict(Decimal)
    dates = defaultdict(set)
    for index, asset in enumerate(funds["assets"]):
        if not verify(asset["evidence"]):
            report.add("confirm", "FUND_EVIDENCE_UNVERIFIED", index)
        if asset["count"]:
            counted[asset["economic_id"]] += 1
            currency = asset["currency"]
            amount = Decimal(asset["amount"])
            totals[currency] += amount
            dates[currency].add(asset["as_of"])
            if asset.get("available_for_trip") is True:
                available[currency] += amount
    if any(number > 1 for number in counted.values()):
        report.add("error", "FUND_DUPLICATE_ECONOMIC_ASSET")
        return {}
    if any(len(values) > 1 for values in dates.values()):
        report.add("warning", "FUND_MIXED_SNAPSHOT_DATES")
    declared, budget = funds["declared_available"], funds["budget"]
    if declared and declared["currency"] not in available:
        report.add("confirm", "DECLARED_FUNDS_NEED_ACCESS_OR_CONVERSION_EVIDENCE")
    elif declared and Decimal(declared["amount"]) > available[declared["currency"]]:
        report.add("confirm", "DECLARED_FUNDS_EXCEED_DOCUMENTED_ACCESSIBLE_FUNDS")
    if declared and budget:
        if budget["currency"] != declared["currency"]:
            report.add("confirm", "BUDGET_NEEDS_CURRENCY_RECONCILIATION")
        elif Decimal(budget["amount"]) > Decimal(declared["amount"]):
            report.add("confirm", "BUDGET_EXCEEDS_DECLARED_FUNDS")
    return {currency: format(value, "f") for currency, value in sorted(totals.items())}


def check_channel(facts, report):
    selected = facts.get("channel", {}).get("value")
    if selected not in ("PORTAL_NEW", "PORTAL", "SECURE_ACCOUNT", "PAPER") and selected is not None:
        report.add("confirm", "CHANNEL_NEEDS_CONFIRMATION")
    if selected == "PORTAL_NEW":
        for key in ("adult", "first_ircc_application", "applying_alone", "no_representative"):
            condition = facts.get(key, {})
            if not confirmed(condition) or type(condition.get("value")) is not bool:
                report.add("confirm", "NEW_PORTAL_ELIGIBILITY_UNCONFIRMED", key)
            elif not condition["value"]:
                report.add("error", "NEW_PORTAL_ELIGIBILITY_MISMATCH", key)
    event_channel = facts.get("event_required_channel", {})
    if confirmed(event_channel) and selected != event_channel["value"]:
        report.add("error", "EVENT_CHANNEL_MISMATCH")
    event = facts.get("event_registered", {})
    if confirmed(event) and event["value"] is True and not confirmed(facts.get("event_code", {})):
        report.add("confirm", "REGISTERED_EVENT_CODE_UNCONFIRMED")


def check_travel(facts, report):
    values = {}
    for key in ("travel_start", "travel_end", "leave_start", "leave_end", "arrive_home"):
        if confirmed(facts.get(key, {})):
            try:
                values[key] = date.fromisoformat(facts[key]["value"])
            except (TypeError, ValueError):
                report.add("error", "DATE_INVALID", key)
    if any(a in values and b in values and values[a] > values[b] for a, b in (
        ("travel_start", "travel_end"), ("travel_end", "arrive_home"), ("leave_start", "leave_end"),
    )):
        report.add("error", "TRAVEL_OR_LEAVE_DATES_REVERSED")
    if (("leave_start" in values and "travel_start" in values and values["travel_start"] < values["leave_start"])
            or ("leave_end" in values and values.get("arrive_home", values.get("travel_end", date.min)) > values["leave_end"])):
        report.add("confirm", "TRAVEL_OUTSIDE_RECORDED_LEAVE")


def validate_case(root):
    root = require_case(root)
    case = read_json(case_file(root, "State/case_facts.json"))
    entries = read_json(case_file(root, "State/evidence_manifest.json"))["evidence"]
    schema = read_json(Path(__file__).with_name("case.schema.json"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    report = Report()
    if not validator.is_valid(case):
        report.add("error", "CASE_SCHEMA_INVALID")
        return report.result()

    def verify(key):
        return verified_evidence(root, entries.get(key, {}))

    facts = case["facts"]
    for index, key in enumerate(case["required_fields"]):
        if not confirmed(facts.get(key, {})):
            report.add("confirm", "REQUIRED_FACT_UNCONFIRMED", index)
    for index, fact in enumerate(facts.values()):
        if fact["status"] == "CONFLICT":
            report.add("confirm", "FACT_CONFLICT", index)
        if fact["status"] == "VERIFIED" and (not fact["locator"] or not verify(fact["evidence"])):
            report.add("error", "FACT_PROVENANCE_UNVERIFIED", index)
    for index, group in enumerate(case.get("consistency_groups", [])):
        values = [canonical(facts[key]["value"]) for key in group if confirmed(facts.get(key, {}))]
        if values and any(value != values[0] for value in values[1:]):
            report.add("confirm", "FIELD_VALUES_INCONSISTENT", index)
    check_channel(facts, report)
    check_travel(facts, report)
    check_timeline(case["timeline"], verify, report)
    totals = check_funds(case["funds"], verify, report)
    return report.result(funds_totals_by_currency=totals)
