#!/usr/bin/env python3
"""Manage the bounty-pipeline program queue (stdlib only).

Usage:
    queue.py [--state-dir DIR] init
    queue.py [--state-dir DIR] add --name NAME [--source S] [--policy-url URL]
                                   [--organization ORG] [--category CAT]
                                   [--reason TEXT] [--score N]
    queue.py [--state-dir DIR] list [--status STATUS]
    queue.py [--state-dir DIR] show <id>
    queue.py [--state-dir DIR] update <id> [--status STATUS] [--reason TEXT]
                                           [--score N] [--note TEXT]
                                           [--approval-needed TEXT]
                                           [--clear-approval]
    queue.py [--state-dir DIR] validate
    queue.py [--state-dir DIR] stats
    queue.py [--state-dir DIR] prune --days N [--dry-run]

State lives in <state-dir>/queue.json (default ./state). Unknown extra
fields on entries are preserved across load/save. Status transitions are
checked against the allowed-transition table; illegal transitions are
rejected without modifying the file.
"""

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

STATUSES = [
    "candidate", "vetted", "queued", "hunting", "submitted", "triaging",
    "accepted", "rejected", "paid", "closed", "skipped", "blocked",
]

TRANSITIONS = {
    "candidate": {"vetted", "skipped", "blocked"},
    "vetted": {"queued", "skipped", "blocked"},
    "queued": {"hunting", "skipped", "blocked", "vetted"},
    "hunting": {"submitted", "queued", "closed", "skipped", "blocked"},
    "submitted": {"triaging", "accepted", "rejected", "blocked"},
    "triaging": {"accepted", "rejected", "blocked"},
    "accepted": {"paid", "closed", "blocked"},
    "rejected": {"closed", "triaging"},
    "paid": {"closed"},
    "blocked": {"candidate", "vetted", "queued", "hunting", "submitted",
                "triaging", "skipped", "closed"},
    "skipped": {"candidate"},
    "closed": {"candidate"},
}

REQUIRED_FIELDS = [
    "id", "name", "source", "policy_url", "organization", "category",
    "status", "score", "scored_at", "reason", "found_at", "updated_at",
    "history", "hunt", "findings", "submission", "approval_needed",
]


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_ts(value):
    """Parse an ISO-8601 timestamp; return aware datetime or None."""
    if not value or not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def slugify(name):
    slug = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return slug or "program"


def normalize_text(value):
    return re.sub(r"[^a-z0-9]+", "", (value or "").lower())


def normalize_url(value):
    url = (value or "").strip().lower()
    url = re.sub(r"^https?://", "", url)
    url = re.sub(r"^www\.", "", url)
    return url.rstrip("/")


def queue_path(state_dir):
    return Path(state_dir) / "queue.json"


def is_paused(state_dir):
    return (Path(state_dir) / "PAUSED").exists()


def load_queue(state_dir, required=True):
    path = queue_path(state_dir)
    if not path.exists():
        if required:
            raise SystemExit(
                f"error: {path} not found; run 'queue.py --state-dir "
                f"{state_dir} init' first")
        return {"version": 1, "programs": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("programs"), list):
        raise SystemExit(f"error: {path} is not a valid queue file "
                         "(expected {\"version\":1,\"programs\":[...]})")
    return data


def save_queue(state_dir, data):
    path = queue_path(state_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def new_entry(name, source="", policy_url="", organization="",
              category="", reason="", score=None):
    ts = now_iso()
    return {
        "id": slugify(name),
        "name": name,
        "source": source or "",
        "policy_url": policy_url or "",
        "organization": organization or "",
        "category": category or "",
        "status": "candidate",
        "score": score,
        "scored_at": ts if score is not None else None,
        "reason": reason or "",
        "found_at": ts,
        "updated_at": ts,
        "history": [{"date": ts, "event": "added",
                     "note": reason or "added as candidate"}],
        "hunt": {"started_at": None, "ended_at": None, "hours": 0},
        "findings": {"suspected": 0, "confirmed": 0, "submitted": 0,
                     "accepted": 0, "rejected": 0},
        "submission": {"reference": None, "submitted_at": None,
                       "ack_due": None, "embargo_until": None,
                       "outcome": None, "reward_amount": None,
                       "reward_currency": None},
        "approval_needed": None,
    }


def find_duplicate(programs, name, policy_url, organization):
    """Return (entry, matched_on) if a duplicate exists, else (None, None).

    Duplicate = same normalized name, same non-empty normalized policy_url,
    or same normalized name+organization pair.
    """
    n_name = normalize_text(name)
    n_url = normalize_url(policy_url)
    n_org = normalize_text(organization)
    for entry in programs:
        if n_name and normalize_text(entry.get("name")) == n_name:
            return entry, "name"
        if n_url and normalize_url(entry.get("policy_url")) == n_url:
            return entry, "policy_url"
        if (n_name and n_org
                and normalize_text(entry.get("name")) == n_name
                and normalize_text(entry.get("organization")) == n_org):
            return entry, "name+organization"
    return None, None


def unique_id(programs, base):
    taken = {e.get("id") for e in programs}
    if base not in taken:
        return base
    i = 2
    while f"{base}-{i}" in taken:
        i += 1
    return f"{base}-{i}"


def cmd_init(args):
    state = Path(args.state_dir)
    state.mkdir(parents=True, exist_ok=True)
    created = []
    qpath = state / "queue.json"
    if not qpath.exists():
        qpath.write_text(json.dumps({"version": 1, "programs": []}, indent=2)
                         + "\n", encoding="utf-8")
        created.append(str(qpath))
    apath = state / "pending-approvals.json"
    if not apath.exists():
        apath.write_text(json.dumps({"version": 1, "approvals": []}, indent=2)
                         + "\n", encoding="utf-8")
        created.append(str(apath))
    if created:
        print("initialized: " + ", ".join(created))
    else:
        print(f"already initialized: {state} (nothing overwritten)")
    return 0


def cmd_add(args):
    data = load_queue(args.state_dir)
    dup, matched = find_duplicate(data["programs"], args.name,
                                  args.policy_url, args.organization)
    if dup is not None:
        print(f"error: duplicate ({matched}) of existing entry "
              f"'{dup.get('id')}' ({dup.get('name')}, "
              f"status={dup.get('status')}); not added", file=sys.stderr)
        return 1
    entry = new_entry(args.name, args.source, args.policy_url,
                      args.organization, args.category, args.reason,
                      args.score)
    entry["id"] = unique_id(data["programs"], entry["id"])
    data["programs"].append(entry)
    save_queue(args.state_dir, data)
    print(f"added {entry['id']} ({entry['name']}) as candidate")
    return 0


def cmd_list(args):
    data = load_queue(args.state_dir)
    if is_paused(args.state_dir):
        print("PAUSED: state/PAUSED flag present")
    programs = data["programs"]
    if args.status:
        programs = [p for p in programs if p.get("status") == args.status]
    if not programs:
        print("(no programs)")
        return 0
    for p in programs:
        score = "-" if p.get("score") is None else p.get("score")
        print(f"{p.get('id')}\t{p.get('status')}\tscore={score}\t"
              f"{p.get('name')}\t[{p.get('source') or '-'}]")
    print(f"total: {len(programs)}")
    return 0


def get_entry(data, entry_id):
    for entry in data["programs"]:
        if entry.get("id") == entry_id:
            return entry
    raise SystemExit(f"error: no program with id '{entry_id}'")


def cmd_show(args):
    data = load_queue(args.state_dir)
    print(json.dumps(get_entry(data, args.id), indent=2, ensure_ascii=False))
    return 0


def cmd_update(args):
    data = load_queue(args.state_dir)
    entry = get_entry(data, args.id)
    ts = now_iso()
    notes = []
    if args.status and args.status != entry.get("status"):
        current = entry.get("status")
        allowed = TRANSITIONS.get(current, set())
        if args.status not in allowed:
            print(f"error: illegal transition {current} -> {args.status} "
                  f"for '{args.id}' (allowed: "
                  f"{', '.join(sorted(allowed)) or 'none'})",
                  file=sys.stderr)
            return 1
        entry["status"] = args.status
        notes.append(f"status {current} -> {args.status}")
        hunt = entry.setdefault("hunt", {})
        if args.status == "hunting" and not hunt.get("started_at"):
            hunt["started_at"] = ts
        if current == "hunting" and args.status != "hunting":
            hunt["ended_at"] = ts
        submission = entry.setdefault("submission", {})
        if args.status == "submitted" and not submission.get("submitted_at"):
            submission["submitted_at"] = ts
    if args.reason is not None:
        entry["reason"] = args.reason
        notes.append("reason updated")
    if args.score is not None:
        entry["score"] = args.score
        entry["scored_at"] = ts
        notes.append(f"score={args.score}")
    if args.approval_needed is not None:
        entry["approval_needed"] = args.approval_needed
        notes.append("approval_needed set")
    if args.clear_approval:
        entry["approval_needed"] = None
        notes.append("approval_needed cleared")
    if args.note:
        notes.append(args.note)
    if not notes:
        print("error: nothing to update (pass --status/--reason/--score/"
              "--note/--approval-needed/--clear-approval)", file=sys.stderr)
        return 1
    entry["updated_at"] = ts
    entry.setdefault("history", []).append(
        {"date": ts, "event": "update", "note": "; ".join(notes)})
    save_queue(args.state_dir, data)
    print(f"updated {args.id}: {'; '.join(notes)}")
    return 0


def validate_data(data):
    errors = []
    if data.get("version") != 1:
        errors.append(f"version must be 1, got {data.get('version')!r}")
    seen_ids = set()
    for i, entry in enumerate(data.get("programs", [])):
        label = entry.get("id") or f"programs[{i}]"
        if not isinstance(entry, dict):
            errors.append(f"programs[{i}]: not an object")
            continue
        for field in REQUIRED_FIELDS:
            if field not in entry:
                errors.append(f"{label}: missing field '{field}'")
        if entry.get("id") in seen_ids:
            errors.append(f"{label}: duplicate id")
        seen_ids.add(entry.get("id"))
        if entry.get("status") not in STATUSES:
            errors.append(f"{label}: invalid status {entry.get('status')!r}")
        if entry.get("score") is not None and not isinstance(
                entry.get("score"), (int, float)):
            errors.append(f"{label}: score must be a number or null")
        for field in ("history",):
            if field in entry and not isinstance(entry[field], list):
                errors.append(f"{label}: {field} must be a list")
        for field in ("hunt", "findings", "submission"):
            if field in entry and not isinstance(entry[field], dict):
                errors.append(f"{label}: {field} must be an object")
        for field in ("found_at", "updated_at", "scored_at"):
            if entry.get(field) is not None and parse_ts(entry[field]) is None:
                errors.append(f"{label}: {field} is not ISO-8601: "
                              f"{entry[field]!r}")
        findings = entry.get("findings") or {}
        for key in ("suspected", "confirmed", "submitted", "accepted",
                    "rejected"):
            if key in findings and not isinstance(findings[key], (int, float)):
                errors.append(f"{label}: findings.{key} must be a number")
        if entry.get("approval_needed") is not None and not isinstance(
                entry.get("approval_needed"), str):
            errors.append(f"{label}: approval_needed must be null or string")
    return errors


def cmd_validate(args):
    data = load_queue(args.state_dir)
    errors = validate_data(data)
    if errors:
        for err in errors:
            print(f"invalid: {err}", file=sys.stderr)
        return 1
    print(f"valid: {len(data['programs'])} program(s), schema ok")
    return 0


def compute_stats(programs):
    counts = Counter(p.get("status") for p in programs)
    accepted = counts.get("accepted", 0)
    rejected = counts.get("rejected", 0)
    denom = accepted + rejected
    acceptance_rate = (accepted / denom) if denom else None

    def breakdown(key):
        out = {}
        for p in programs:
            name = p.get(key) or "(none)"
            bucket = out.setdefault(name, {"count": 0, "accepted": 0})
            bucket["count"] += 1
            if p.get("status") in ("accepted", "paid"):
                bucket["accepted"] += 1
        return out

    total_hours = 0.0
    findings_tot = Counter()
    rewards = Counter()
    for p in programs:
        hours = (p.get("hunt") or {}).get("hours")
        if isinstance(hours, (int, float)):
            total_hours += hours
        for key in ("suspected", "confirmed", "submitted", "accepted",
                    "rejected"):
            val = (p.get("findings") or {}).get(key)
            if isinstance(val, (int, float)):
                findings_tot[key] += val
        sub = p.get("submission") or {}
        amount = sub.get("reward_amount")
        if isinstance(amount, (int, float)):
            rewards[sub.get("reward_currency") or "(unspecified)"] += amount

    def ratio(num, den):
        return (num / den) if den else None

    return {
        "total": len(programs),
        "counts": {s: counts.get(s, 0) for s in STATUSES},
        "acceptance_rate": acceptance_rate,
        "accepted": accepted,
        "rejected": rejected,
        "by_source": breakdown("source"),
        "by_category": breakdown("category"),
        "total_hunt_hours": total_hours,
        "findings": dict(findings_tot),
        "ratios": {
            "suspected_to_confirmed": ratio(findings_tot["confirmed"],
                                            findings_tot["suspected"]),
            "confirmed_to_accepted": ratio(findings_tot["accepted"],
                                           findings_tot["confirmed"]),
            "suspected_to_accepted": ratio(findings_tot["accepted"],
                                           findings_tot["suspected"]),
        },
        "rewards_by_currency": dict(rewards),
    }


def fmt_ratio(value):
    return "n/a" if value is None else f"{value:.1%}"


def cmd_stats(args):
    data = load_queue(args.state_dir)
    stats = compute_stats(data["programs"])
    print(f"programs: {stats['total']}")
    print("counts by status:")
    for status in STATUSES:
        print(f"  {status}: {stats['counts'][status]}")
    print(f"acceptance rate: {fmt_ratio(stats['acceptance_rate'])} "
          f"(accepted={stats['accepted']}, rejected={stats['rejected']})")
    for label, key in (("source", "by_source"), ("category", "by_category")):
        print(f"by {label} (count, accepted incl. paid):")
        for name in sorted(stats[key]):
            b = stats[key][name]
            print(f"  {name}: count={b['count']} accepted={b['accepted']}")
    print(f"total hunt hours: {stats['total_hunt_hours']:g}")
    f = stats["findings"]
    print("findings: " + ", ".join(
        f"{k}={f.get(k, 0):g}" for k in
        ("suspected", "confirmed", "submitted", "accepted", "rejected")))
    r = stats["ratios"]
    print(f"ratios: suspected->confirmed "
          f"{fmt_ratio(r['suspected_to_confirmed'])}, "
          f"confirmed->accepted {fmt_ratio(r['confirmed_to_accepted'])}, "
          f"suspected->accepted {fmt_ratio(r['suspected_to_accepted'])}")
    if stats["rewards_by_currency"]:
        print("rewards by currency:")
        for currency in sorted(stats["rewards_by_currency"]):
            print(f"  {currency}: {stats['rewards_by_currency'][currency]:g}")
    else:
        print("rewards by currency: (none recorded)")
    return 0


def cmd_prune(args):
    data = load_queue(args.state_dir)
    cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)
    keep, move = [], []
    for entry in data["programs"]:
        stamp = parse_ts(entry.get("updated_at")) or parse_ts(
            entry.get("found_at"))
        if (entry.get("status") in ("closed", "skipped")
                and stamp is not None and stamp < cutoff):
            move.append(entry)
        else:
            keep.append(entry)
    if not move:
        print(f"nothing to prune (no closed/skipped older than "
              f"{args.days} day(s))")
        return 0
    for entry in move:
        print(f"{'would archive' if args.dry_run else 'archiving'} "
              f"{entry.get('id')} ({entry.get('status')}, "
              f"updated_at={entry.get('updated_at')})")
    if args.dry_run:
        print(f"dry-run: {len(move)} entr(ies) would move to archive.json; "
              "nothing changed")
        return 0
    archive_path = Path(args.state_dir) / "archive.json"
    archive = {"version": 1, "programs": []}
    if archive_path.exists():
        try:
            loaded = json.loads(archive_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(
                    loaded.get("programs"), list):
                archive = loaded
        except (OSError, json.JSONDecodeError) as exc:
            print(f"error: cannot read {archive_path}: {exc}",
                  file=sys.stderr)
            return 1
    archive["programs"].extend(move)
    tmp = archive_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(archive, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    tmp.replace(archive_path)
    data["programs"] = keep
    save_queue(args.state_dir, data)
    print(f"archived {len(move)} entr(ies) to {archive_path}")
    return 0


def score_value(text):
    try:
        return int(text)
    except ValueError:
        return float(text)


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--state-dir", default=argparse.SUPPRESS,
                        help="state directory (default ./state)")
    parser = argparse.ArgumentParser(
        description="Manage the bounty-pipeline program queue.")
    parser.add_argument("--state-dir", default="./state",
                        help="state directory (default ./state)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", parents=[common],
                   help="create state dir and empty state files")

    p = sub.add_parser("add", parents=[common], help="add a candidate")
    p.add_argument("--name", required=True)
    p.add_argument("--source", default="")
    p.add_argument("--policy-url", default="")
    p.add_argument("--organization", default="")
    p.add_argument("--category", default="")
    p.add_argument("--reason", default="")
    p.add_argument("--score", type=score_value, default=None)

    p = sub.add_parser("list", parents=[common], help="list programs")
    p.add_argument("--status", choices=STATUSES, default=None)

    p = sub.add_parser("show", parents=[common], help="show one program")
    p.add_argument("id")

    p = sub.add_parser("update", parents=[common], help="update a program")
    p.add_argument("id")
    p.add_argument("--status", choices=STATUSES, default=None)
    p.add_argument("--reason", default=None)
    p.add_argument("--score", type=score_value, default=None)
    p.add_argument("--note", default=None)
    p.add_argument("--approval-needed", default=None)
    p.add_argument("--clear-approval", action="store_true")

    sub.add_parser("validate", parents=[common], help="validate queue schema")
    sub.add_parser("stats", parents=[common], help="print queue analytics")

    p = sub.add_parser("prune", parents=[common],
                       help="archive old closed/skipped entries")
    p.add_argument("--days", type=int, required=True)
    p.add_argument("--dry-run", action="store_true")

    args = parser.parse_args(argv)
    handlers = {
        "init": cmd_init, "add": cmd_add, "list": cmd_list,
        "show": cmd_show, "update": cmd_update, "validate": cmd_validate,
        "stats": cmd_stats, "prune": cmd_prune,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
