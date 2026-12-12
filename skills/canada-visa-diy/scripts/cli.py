"""JSON-output CLI for the local case and release checks."""
import argparse
import json
from pathlib import Path

from .application import advance, can_automate, state_summary
from .audit_pii import audit
from .check_uploads import check_uploads
from .common import Blocked
from .init_case import init_case
from .pdf_pipeline import compare, compress, inspect_pdf, merge, render, rotate
from .validate_case import validate_case
from .validate_translation import validate_translation


def parser():
    command = argparse.ArgumentParser(prog="visa-diy")
    sub = command.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("case", type=Path)
    init.add_argument("--synthetic", action="store_true")
    for name in ("validate", "uploads", "status"):
        sub.add_parser(name).add_argument("case", type=Path)
    move = sub.add_parser("record-stage")
    move.add_argument("case", type=Path)
    move.add_argument("stage")
    move.add_argument("evidence_id")
    sub.add_parser("action-check").add_argument("action")
    sub.add_parser("translation").add_argument("manifest", type=Path)

    privacy = sub.add_parser("audit")
    privacy.add_argument("directory", type=Path)
    privacy.add_argument("--mode", choices=["worktree", "index", "history"], default="worktree")
    privacy.add_argument("--allowlist", type=Path)
    privacy.add_argument("--blacklist", type=Path)

    pdf = sub.add_parser("pdf").add_subparsers(dest="operation", required=True)
    pdf.add_parser("inspect").add_argument("source", type=Path)
    merger = pdf.add_parser("merge")
    merger.add_argument("destination", type=Path)
    merger.add_argument("inputs", type=Path, nargs="+")
    for name in ("rotate", "compress", "render", "compare"):
        child = pdf.add_parser(name)
        child.add_argument("source", type=Path)
        child.add_argument("destination", type=Path)
        if name == "rotate":
            child.add_argument("--degrees", type=int, required=True)
            child.add_argument("--pages", type=int, nargs="+")
        elif name == "compress":
            child.add_argument("--max-bytes", type=int, required=True)
        else:
            child.add_argument("--dpi", type=int, default=150)
    return command


def main(argv=None):
    args = vars(parser().parse_args(argv))
    command = args.pop("command")
    commands = {
        "init": init_case, "validate": validate_case, "uploads": check_uploads, "status": state_summary,
        "record-stage": advance, "translation": validate_translation, "audit": audit,
    }
    operations = {"inspect": inspect_pdf, "merge": merge, "rotate": rotate, "compress": compress,
                  "render": render, "compare": compare}
    try:
        if command == "action-check":
            allowed = can_automate(args["action"])
            result = {"ok": allowed, "code": "DRAFT_ACTION" if allowed else "HUMAN_REQUIRED"}
        elif command == "pdf":
            function = operations[args.pop("operation")]
            if function is compare:
                result = compare(args["source"], args["destination"], args["dpi"])
            elif "source" in args:
                result = function(args.pop("source"), **args)
            else:
                result = function(**args)
        elif command in {"init", "validate", "uploads", "status", "record-stage"}:
            result = commands[command](args.pop("case"), **args)
        elif command == "translation":
            result = validate_translation(args["manifest"])
        else:
            result = audit(args.pop("directory"), **args)
    except Blocked as error:
        result = {"ok": False, "code": str(error)}
    except (OSError, KeyError, ValueError, TypeError, AttributeError, RuntimeError) as error:
        result = {"ok": False, "code": "LOCAL_INPUT_OR_OPERATION_FAILED", "error_type": type(error).__name__}
    print(json.dumps(result, ensure_ascii=True, sort_keys=True, allow_nan=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
