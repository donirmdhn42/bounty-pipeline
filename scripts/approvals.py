#!/usr/bin/env python3
"""Track pending operator approvals for bounty-pipeline (stdlib only).

Usage:
    approvals.py [--state-dir DIR] list
    approvals.py [--state-dir DIR] add --kind authorization|submit|decision
                                       --program ID_OR_NAME --summary TEXT
                                       [--evidence TEXT]
    approvals.py [--state-dir DIR] resolve <id> --resolution TEXT

State lives in <state-dir>/pending-approvals.json (default ./state).
`list` shows pending approvals from that file plus any queue entry whose
approval_needed field is set. `resolve` only records the operator's
decision; it never executes, submits, or authorizes anything by itself.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

KINDS = ("authorization", "submit", "decision")


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def approvals_path(state_dir):
    return Path(state_dir) / "pending-approvals.json"


def load_approvals(state_dir, required=False):
    path = approvals_path(state_dir)
    if not path.exists():
        if required:
            raise SystemExit(f"error: {path} not found; run queue.py init "
                             "first")
        return {"version": 1, "approvals": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")
    if not isinstance(data, dict) or not isinstance(
            data.get("approvals"), list):
        raise SystemExit(f"error: {path} is not a valid approvals file "
                         "(expected {\"version\":1,\"approvals\":[...]})")
    return data


def save_approvals(state_dir, data):
    path = approvals_path(state_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def load_queue_programs(state_dir):
    path = Path(state_dir) / "queue.json"
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")
    programs = data.get("programs") if isinstance(data, dict) else None
    return programs if isinstance(programs, list) else []


def pending_items(state_dir):
    """Return (file_approvals_pending, queue_entries_needing_approval)."""
    data = load_approvals(state_dir)
    pending = [a for a in data["approvals"] if a.get("status") == "pending"]
    flagged = [p for p in load_queue_programs(state_dir)
               if p.get("approval_needed")]
    return pending, flagged


def cmd_list(args):
    if (Path(args.state_dir) / "PAUSED").exists():
        print("PAUSED: state/PAUSED flag present")
    pending, flagged = pending_items(args.state_dir)
    if not pending and not flagged:
        print("(no pending approvals)")
        return 0
    for a in pending:
        print(f"{a.get('id')}\t[{a.get('kind')}]\t{a.get('program')}\t"
              f"{a.get('summary')}\t(created {a.get('created_at')})")
        if a.get("evidence"):
            print(f"\tevidence: {a['evidence']}")
    for p in flagged:
        print(f"queue:{p.get('id')}\t[approval_needed]\t{p.get('name')}\t"
              f"{p.get('approval_needed')}")
    print(f"total pending: {len(pending) + len(flagged)} "
          f"({len(pending)} approval record(s), "
          f"{len(flagged)} queue flag(s))")
    return 0


def cmd_add(args):
    data = load_approvals(args.state_dir)
    taken = {a.get("id") for a in data["approvals"]}
    n = len(data["approvals"]) + 1
    while f"apr-{n:03d}" in taken:
        n += 1
    approval = {
        "id": f"apr-{n:03d}",
        "kind": args.kind,
        "program": args.program,
        "summary": args.summary,
        "evidence": args.evidence or "",
        "created_at": now_iso(),
        "status": "pending",
        "resolution": None,
        "resolved_at": None,
    }
    data["approvals"].append(approval)
    save_approvals(args.state_dir, data)
    print(f"added {approval['id']} [{approval['kind']}] "
          f"{approval['program']}: {approval['summary']}")
    return 0


def cmd_resolve(args):
    data = load_approvals(args.state_dir, required=True)
    for approval in data["approvals"]:
        if approval.get("id") == args.id:
            if approval.get("status") != "pending":
                print(f"error: {args.id} is already "
                      f"{approval.get('status')} "
                      f"(resolution: {approval.get('resolution')!r})",
                      file=sys.stderr)
                return 1
            approval["status"] = "resolved"
            approval["resolution"] = args.resolution
            approval["resolved_at"] = now_iso()
            save_approvals(args.state_dir, data)
            print(f"resolved {args.id}: {args.resolution} "
                  "(decision recorded only; nothing executed)")
            return 0
    print(f"error: no approval with id '{args.id}'", file=sys.stderr)
    return 1


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--state-dir", default=argparse.SUPPRESS,
                        help="state directory (default ./state)")
    parser = argparse.ArgumentParser(
        description="Track pending operator approvals "
                    "(records decisions; executes nothing).")
    parser.add_argument("--state-dir", default="./state",
                        help="state directory (default ./state)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", parents=[common], help="list pending approvals")

    p = sub.add_parser("add", parents=[common], help="add a pending approval")
    p.add_argument("--kind", choices=KINDS, required=True)
    p.add_argument("--program", required=True)
    p.add_argument("--summary", required=True)
    p.add_argument("--evidence", default="")

    p = sub.add_parser("resolve", parents=[common],
                       help="record the operator's decision")
    p.add_argument("id")
    p.add_argument("--resolution", required=True)

    args = parser.parse_args(argv)
    handlers = {"list": cmd_list, "add": cmd_add, "resolve": cmd_resolve}
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
