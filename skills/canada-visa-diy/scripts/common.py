"""Case path handling and redacted validation results."""
import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath


class Blocked(ValueError):
    """A stable diagnostic code without case contents or a local path."""


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_json(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def new_json(path, data):
    with Path(path).open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def case_file(root, reference):
    if not isinstance(reference, str) or not reference or "\\" in reference or ":" in reference:
        raise Blocked("UNSAFE_CASE_PATH")
    relative = Path(reference)
    if relative.is_absolute() or PureWindowsPath(reference).drive or ".." in relative.parts:
        raise Blocked("UNSAFE_CASE_PATH")
    current = Path(root).resolve()
    for part in relative.parts:
        current /= part
        if current.is_symlink() or getattr(current, "is_junction", lambda: False)():
            raise Blocked("UNSAFE_CASE_PATH")
    if not current.resolve().is_relative_to(Path(root).resolve()):
        raise Blocked("UNSAFE_CASE_PATH")
    return current


def require_case(root):
    root = Path(root).resolve()
    if not case_file(root, "State/application_state.json").is_file():
        raise Blocked("CASE_NOT_INITIALIZED")
    return root


def outside_git(destination):
    destination = Path(destination).resolve()
    for parent in (destination, *destination.parents):
        if (parent / ".git").exists() or (parent / ".git").is_symlink():
            raise Blocked("CASE_INSIDE_GIT")
        if (parent / "HEAD").is_file() and (parent / "objects").is_dir() and (parent / "refs").is_dir():
            raise Blocked("CASE_INSIDE_GIT")
    return destination


def output_path(destination):
    path = Path(destination)
    if any(part.lower() == "01_raw" for part in path.absolute().parts + path.resolve().parts):
        raise Blocked("RAW_OUTPUT_FORBIDDEN")
    if path.exists() or path.is_symlink():
        raise Blocked("OUTPUT_ALREADY_EXISTS")
    if not path.parent.is_dir():
        raise Blocked("OUTPUT_PARENT_MISSING")
    return path


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else _digest(handle)


def _digest(handle):
    result = hashlib.sha256()
    for block in iter(lambda: handle.read(1 << 20), b""):
        result.update(block)
    return result.hexdigest()


def git(root, *args, input_bytes=None):
    return subprocess.run(
        ["git", "-C", str(root), *args], input=input_bytes, capture_output=True, check=True
    ).stdout


@dataclass
class Report:
    findings: list = field(default_factory=list)

    def add(self, severity, code, item=None):
        entry = {"severity": severity, "code": code}
        if item is not None:
            entry["item"] = item
        self.findings.append(entry)

    def result(self, **details):
        return {
            "ok": not any(item["severity"] != "warning" for item in self.findings),
            "findings": self.findings,
            **details,
        }
