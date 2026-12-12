"""Create a new case without copying any private inputs."""
from .common import Blocked, new_json, outside_git, utc_now


def init_case(destination, synthetic=False):
    root = outside_git(destination)
    root.parent.mkdir(parents=True, exist_ok=True)
    try:
        root.mkdir(mode=0o700)
    except FileExistsError as error:
        raise Blocked("CASE_DESTINATION_ALREADY_EXISTS") from error

    for directory in ("01_Raw", "02_Processed", "03_Upload", "04_Receipts", "05_Audit", "State"):
        (root / directory).mkdir(mode=0o700)
    state = root / "State"
    new_json(state / "case_facts.json", {
        "schema_version": 1, "synthetic": synthetic, "facts": {},
        "required_fields": [], "timeline": {"window": None, "periods": []},
        "funds": {"assets": [], "declared_available": None, "budget": None},
    })
    new_json(state / "evidence_manifest.json", {"schema_version": 1, "evidence": {}})
    new_json(state / "upload_manifest.json", {"schema_version": 1, "slots": []})
    new_json(state / "application_state.json", {
        "schema_version": 1, "synthetic": synthetic,
        "stage": "INITIALIZED", "updated_at": utc_now(), "events": [],
    })
    (state / "decision_log.jsonl").touch(mode=0o600, exist_ok=False)
    return {"ok": True, "stage": "INITIALIZED", "synthetic": synthetic}
