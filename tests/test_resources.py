from datetime import date
import json
import re
from urllib.parse import urlsplit

import pytest
from check_resources import classify, INDEX

ROOT = INDEX.parents[3]
RESOURCES = json.loads(INDEX.read_text(encoding="utf-8"))


def test_index_integrity():
    assert len({item["id"] for item in RESOURCES}) == len(RESOURCES) == len({item["url"] for item in RESOURCES})
    assert {entry["source_type"] for entry in RESOURCES} == {
        "official_rule", "official_service", "institutional_guidance",
        "community_experience", "local_case_observation"
    }
    for item in RESOURCES:
        assert all(item[k] for k in ("id", "title", "provider", "url", "description"))
        for key in ("tasks", "application_channels", "applicable_regions"):
            assert isinstance(item[key], list) and all(item[key]) and item[key]
        for key in ("requires_login", "live_check_required"):
            assert type(item[key]) is bool
        url = urlsplit(item["url"])
        kind = item["source_type"]
        if kind == "local_case_observation":
            assert not url.scheme and (INDEX.parent / url.path).is_file()
        else:
            assert url.scheme == "https" and url.hostname and not url.username and not url.password
        if kind == "community_experience":
            assert url.hostname == "github.com" and re.search(r"/tree/[0-9a-f]{40}$", url.path)
        elif kind == "official_rule":
            assert item["provider"] == "IRCC" and url.hostname.endswith(".canada.ca")
        elif kind == "official_service":
            assert url.hostname != "github.com"
        if item["verification_status"] == "VERIFIED":
            date.fromisoformat(item["last_verified"])
        else:
            assert item["verification_status"] == "MANUAL_REVIEW_REQUIRED"
            assert item["last_verified"] is None and item["live_check_required"]


def test_readme_resources_and_task_routes():
    by_id = {entry["id"]: entry for entry in RESOURCES}
    for filename in ("README.md", "README.zh-CN.md"):
        text = (ROOT / filename).read_text(encoding="utf-8")
        for key in ("apply", "accounts", "fees", "times", "webform", "booking", "bring",
                    "passport", "nia", "etax", "insurance", "reports"):
            assert f"]({by_id[key]['url']})" in text
    skill = (INDEX.parent.parent / "SKILL.md").read_text(encoding="utf-8")
    for filename in ("resource-index.json", "conference-travel.md", "common-pitfalls.md",
                     "biometrics-and-vfs.md", "post-submission.md"):
        assert f"](references/{filename})" in skill
    assert {"apply", "login", "travel-history", "bil", "status", "passport", "conference", "pdf"} <= {
        task for entry in RESOURCES for task in entry["tasks"]
    }


@pytest.mark.parametrize("status,body,expected", [
    (200, b"public page", "VERIFIED"), (302, b"", "REDIRECTED"),
    (403, b"", "MANUAL_REVIEW_REQUIRED"), (200, b"captcha", "MANUAL_REVIEW_REQUIRED"),
    (429, b"", "TEMPORARILY_UNAVAILABLE"), (401, b"", "AUTH_REQUIRED"),
    (404, b"", "BROKEN"), (503, b"", "TEMPORARILY_UNAVAILABLE"),
])
def test_probe_status(status, body, expected):
    assert classify(status, body) == expected


def test_public_guide_destinations_are_indexed():
    destinations = {entry["url"] for entry in RESOURCES}
    for guide in INDEX.parent.glob("*.md"):
        for link in re.findall(r"\]\((https://[^) ]+)\)", guide.read_text(encoding="utf-8")):
            if link.startswith("https://github.com/"):
                assert any(link.startswith(url + "/") or link == url for url in destinations)
            else:
                assert link in destinations, guide.name
