"""Optional transport checks for the reviewed public index. Never updates rules."""
import argparse
import json
import ssl
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPRedirectHandler

INDEX = Path(__file__).resolve().parent / "skills/canada-visa-diy/references/resource-index.json"


class StopRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def classify(code, sample):
    if 300 <= code < 400:
        return "REDIRECTED"
    if code == 401:
        return "AUTH_REQUIRED"
    if code in {404, 410}:
        return "BROKEN"
    if code in {408, 429} or code >= 500:
        return "TEMPORARILY_UNAVAILABLE"
    if code != 200 or not sample or any(mark in sample.lower() for mark in (
        b"captcha", b"access denied", b"just a moment", b"css error"
    )):
        return "MANUAL_REVIEW_REQUIRED"
    return "VERIFIED"


def probe(url):
    if not url.startswith("https://"):
        return "MANUAL_REVIEW_REQUIRED"
    client = build_opener(StopRedirect())
    for attempt in range(2):
        try:
            with client.open(url, timeout=8) as response:
                return classify(response.status, response.read(32768))
        except HTTPError as error:
            with error:
                if error.code not in {502, 503, 504} or attempt:
                    return classify(error.code, b"")
        except OSError as error:
            if isinstance(getattr(error, "reason", error), ssl.SSLError):
                return "MANUAL_REVIEW_REQUIRED"
        if not attempt:
            time.sleep(1)
    return "TEMPORARILY_UNAVAILABLE"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task")
    args = parser.parse_args()
    for entry in json.loads(INDEX.read_text(encoding="utf-8")):
        if args.task and args.task not in entry["tasks"]:
            continue
        if entry["source_type"] != "local_case_observation":
            print(entry["id"], probe(entry["url"]), flush=True)
