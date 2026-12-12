"""Offline inspection of candidate public files and Git objects."""
import io
import re
import subprocess
import unicodedata
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

from pypdf import PdfReader

from .common import Blocked, Report, git

TEXT = {".md", ".py", ".json", ".jsonl", ".csv", ".yml", ".yaml", ".toml", ".txt", ".xml",
        ".rels", ".svg", ".ini", ".html", ".css"}
IMAGES = {".png", ".jpeg", ".jpg", ".tif", ".tiff", ".bmp", ".gif", ".webp", ".heic"}
PACKAGE = {".zip", ".docx", ".docm", ".xlsx", ".xlsm", ".pptx", ".pptm", ".odt"}
EMAIL = re.compile(r"[\w.+-]+@(?:[\w-]+\.)+[a-z]{2,}", re.I)
RULES = {
    "PHONE_CANDIDATE": re.compile(
        r"(?<![a-z0-9])(?:\+?86[ .-]*)?1[3-9](?:[ .-]*\d){9}(?![a-z0-9])"
        r"|\+[1-9]\d{0,2}[ -]+(?:\d[ -]*){7,13}\d(?!\d)", re.I),
    "NATIONAL_IDENTIFIER_CANDIDATE": re.compile(r"(?<![a-z0-9])\d{17}[\dx](?![a-z0-9])", re.I),
    "PASSPORT_CANDIDATE": re.compile(r"(?<![A-Za-z0-9])[A-Z]{1,2}\d{7,8}(?![A-Za-z0-9])"),
    "VISA_REFERENCE_CANDIDATE": re.compile(
        r"(?<![a-z0-9])(?:CN[A-Z]{2}\d{9,}|V\d{8,}|"
        r"(?:UCI|VAN|IRCC\s*(?:number|no\.?)|application\s*(?:number|no\.?)|"
        r"reservation\s*(?:number|no\.?)|预约编号|申请编号)\s*[:：=#]\s*[a-z0-9-]{6,})", re.I),
    "TAX_ACCOUNT_CANDIDATE": re.compile(
        r"(?<![a-z0-9])(?:\d[ -]?){13,22}\d(?![a-z0-9])|"
        r"(?:tax\s*(?:id|number)|taxpayer\s*id|纳税人识别号|银行账号)\s*[:：]\s*[a-z0-9 -]{6,}", re.I),
    "PRIVATE_PATH_CANDIDATE": re.compile(r"\b[a-z]:[\\/](?:Users[\\/]|[^\\/ \n]+[\\/])|/home/[a-zA-Z0-9._-]+/", re.I),
    "CREDENTIAL_CANDIDATE": re.compile(
        r"\b(?:gh[pousr]_[a-z0-9]{20,}|github_pat_[a-z0-9_]{20,}|sk-[a-z0-9_-]{20,})\b|"
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----|"
        r"(?:password|api[_ -]?key|access[_ -]?token|session[_ -]?cookie)\s*[=:]\s*['\"]?[a-z0-9_+/.-]{16,}", re.I),
}
PRIVATE_NAMES = re.compile(
    r"passport|national.identity|tax.return|bank.statement|biometric.*letter|"
    r"signature|secret|credentials|signed|户口|护照|身份证|流水|签名|收据", re.I)
MAX_FILE_BYTES = 16_000_000
MAX_ARCHIVE_MEMBERS = 128


def scan_text(text, terms, report, label):
    text = unicodedata.normalize("NFKC", text)
    for code, pattern in RULES.items():
        if pattern.search(text):
            report.add("error", code, label)
    if any(not match.group().lower().endswith(("@users.noreply.github.com", "@example.invalid"))
           for match in EMAIL.finditer(text)):
        report.add("error", "EMAIL_CANDIDATE", label)
    if any(term in text.casefold() for term in terms):
        report.add("error", "CUSTOM_BLACKLIST_MATCH", label)


def scan_blob(name, data, terms, report, label, depth=0, release=False):
    scan_text(name, terms, report, label)
    suffix = PurePosixPath(name).suffix.lower()
    if (suffix not in TEXT or depth == 0) and PRIVATE_NAMES.search(PurePosixPath(name).stem):
        report.add("confirm", "PRIVATE_FILENAME_REVIEW", label)
    if len(data) > MAX_FILE_BYTES:
        report.add("confirm", "FILE_TOO_LARGE_TO_AUDIT", label)
        return
    if suffix in TEXT or PurePosixPath(name).name in {".gitignore", "LICENSE", "PUBLIC_FILES"}:
        try:
            scan_text(data.decode("utf-8-sig"), terms, report, label)
        except UnicodeError:
            report.add("confirm", "TEXT_ENCODING_REVIEW", label)
        if suffix == ".svg":
            report.add("confirm", "VISUAL_ASSET_REVIEW", label)
    elif suffix == ".pdf":
        report.add("confirm", "PDF_VISUAL_AND_HIDDEN_DATA_REVIEW", label)
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                report.add("error", "ENCRYPTED_PUBLIC_ARTIFACT", label)
                return
            scan_text(str(reader.metadata), terms, report, label)
            scan_text(reader.xmp_metadata.stream.get_data().decode("utf-8", errors="replace")
                      if reader.xmp_metadata else "", terms, report, label)
            for page in reader.pages:
                scan_text(page.extract_text(), terms, report, label)
        except Exception:
            report.add("error", "PDF_AUDIT_FAILED", label)
    elif suffix in PACKAGE:
        if release or suffix != ".zip":
            report.add("confirm", "ARCHIVE_OR_OFFICE_REVIEW", label)
        try:
            with ZipFile(io.BytesIO(data)) as archive:
                listing = archive.infolist()
                if (depth >= 2 or len(listing) > MAX_ARCHIVE_MEMBERS
                        or sum(item.file_size for item in listing) > MAX_FILE_BYTES):
                    report.add("error", "ARCHIVE_SCAN_LIMIT", label)
                    return
                for item in listing:
                    scan_text(item.filename, terms, report, label)
                    child = PurePosixPath(item.filename)
                    if child.is_absolute() or ".." in child.parts or "\\" in item.filename:
                        report.add("error", "UNSAFE_ARCHIVE_PATH", label)
                    elif not item.is_dir():
                        scan_blob(item.filename, archive.read(item), terms, report, label, depth + 1, release)
        except (BadZipFile, RuntimeError, OSError, NotImplementedError):
            report.add("error", "ARCHIVE_UNREADABLE", label)
    else:
        code = "VISUAL_ASSET_REVIEW" if suffix in IMAGES else "UNINSPECTED_BINARY"
        report.add("confirm", code, label)


def entries(root, mode):
    if mode == "worktree":
        for path in sorted(root.rglob("*")):
            name = path.relative_to(root)
            if any(part in {".git", ".venv", ".pytest_cache", "__pycache__", "build", "dist"}
                   or part.endswith(".egg-info") for part in name.parts):
                continue
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                yield name.as_posix(), "link", b""
            elif path.is_file():
                with path.open("rb") as stream:
                    yield name.as_posix(), "file", stream.read(MAX_FILE_BYTES + 1)
        return
    if mode == "index":
        records = git(root, "ls-files", "--stage", "-z").split(b"\0")
    else:
        for commit in git(root, "rev-list", "--all").splitlines():
            revision = commit.decode("ascii")
            metadata = git(root, "show", "-s", "--format=%an%n%ae%n%cn%n%ce%n%B", revision)
            yield None, "metadata", metadata
            listing = git(root, "ls-tree", "-rz", revision).split(b"\0")
            yield from git_entries(root, listing, mode)
        return
    yield from git_entries(root, records, mode)


def git_entries(root, records, mode):
    for record in filter(None, records):
        metadata, raw_name = record.split(b"\t", 1)
        name = raw_name.decode("utf-8", errors="replace")
        permissions, middle, last = metadata.decode("ascii").split()
        regular = permissions in {"100644", "100755"}
        if not regular or (mode == "index" and last != "0"):
            yield name, "link", b""
            continue
        blob = middle if mode == "index" else last
        if int(git(root, "cat-file", "-s", blob)) > MAX_FILE_BYTES:
            yield name, "oversize", b""
        else:
            yield name, "file", git(root, "cat-file", "blob", blob)


def audit(root, mode="worktree", allowlist=None, blacklist=None):
    root = Path(root).resolve()
    if not root.is_dir() or mode not in {"worktree", "index", "history"}:
        raise Blocked("AUDIT_SCOPE_INVALID")
    terms = []
    if blacklist:
        terms = [unicodedata.normalize("NFKC", line).strip().casefold()
                 for line in Path(blacklist).read_text(encoding="utf-8-sig").splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
    allowed = None
    if allowlist:
        names = Path(allowlist).read_text(encoding="utf-8-sig").splitlines()
        names = [line.strip() for line in names if line.strip() and not line.lstrip().startswith("#")]
        allowed = set(names)
        if not allowed or len(names) != len(allowed):
            raise Blocked("ALLOWLIST_INVALID")
    report = Report()
    found, scanned = set(), set()
    count = metadata_count = 0
    try:
        for index, (name, kind, content) in enumerate(entries(root, mode), 1):
            label = index
            if name and allowed is not None and name not in allowed:
                report.add("error", "FILE_OUTSIDE_PUBLIC_ALLOWLIST", label)
            if kind == "metadata":
                metadata_count += 1
                scan_text(content.decode("utf-8", errors="replace"), terms, report, label)
                continue
            found.add(name)
            if kind != "file":
                report.add("error", "NON_REGULAR_OR_OVERSIZE_PUBLIC_FILE", label)
                continue
            identity = (name, content)
            if mode == "history" and identity in scanned:
                continue
            if mode == "history":
                scanned.add(identity)
            count += 1
            scan_blob(name, content, terms, report, label, release=allowed is not None)
        if allowed is not None and mode != "history" and found != allowed:
            report.add("error", "PUBLIC_ALLOWLIST_NOT_COMPLETE")
        if allowed is not None and mode == "history" and metadata_count == 0:
            report.add("error", "NO_GIT_HISTORY_INSPECTED")
    except (subprocess.CalledProcessError, OSError):
        report.add("error", "AUDIT_COULD_NOT_COMPLETE")
    return report.result(scope=mode, files_scanned=count, commits_scanned=metadata_count,
                         manual_public_review_required=True)
