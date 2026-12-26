#!/usr/bin/env python3
"""Generate a markdown daily digest from bounty-pipeline state (stdlib only).

Usage:
    digest.py [--state-dir DIR] [--date YYYY-MM-DD] [--out FILE]

Reads <state-dir>/queue.json and <state-dir>/pending-approvals.json
(default state dir ./state). Output goes to stdout unless --out is given.
The first section is always "Needs operator decision". Submissions whose
ack_due has passed, or whose embargo_until is within 7 days, are flagged.
"""

import argparse
import json
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

STATUSES = [
    "candidate", "vetted", "queued", "hunting", "submitted", "triaging",
    "accepted", "rejected", "paid", "closed", "skipped", "blocked",
]


def parse_ts(value):
    if not value or not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def load_json(path, required):
    if not path.exists():
        if required:
            raise SystemExit(f"error: {path} not found; run queue.py init "
                             "first")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")


def fmt_ratio(num, den):
    return "n/a" if not den else f"{num / den:.1%}"


def build_digest(state_dir, digest_date):
    state = Path(state_dir)
    queue = load_json(state / "queue.json", required=True)
    programs = queue.get("programs", []) if isinstance(queue, dict) else []
    approvals_data = load_json(state / "pending-approvals.json",
                               required=False) or {"approvals": []}
    pending = [a for a in approvals_data.get("approvals", [])
               if a.get("status") == "pending"]
    flagged = [p for p in programs if p.get("approval_needed")]
    paused = (state / "PAUSED").exists()
    now = datetime.now(timezone.utc)

    lines = [f"# Bounty pipeline digest — {digest_date}", ""]
    if paused:
        lines += ["> **PAUSED** — state/PAUSED flag present; discovery and "
                  "new work are on hold.", ""]

    lines += ["## Needs operator decision", ""]
    if not pending and not flagged:
        lines.append("- (nothing pending)")
    for a in pending:
        lines.append(f"- **{a.get('id')}** [{a.get('kind')}] "
                     f"{a.get('program')}: {a.get('summary')} "
                     f"(since {a.get('created_at')})")
        if a.get("evidence"):
            lines.append(f"  - evidence: {a['evidence']}")
    for p in flagged:
        lines.append(f"- **queue:{p.get('id')}** {p.get('name')}: "
                     f"{p.get('approval_needed')}")
    lines.append("")

    counts = Counter(p.get("status") for p in programs)
    lines += ["## Queue", "",
              f"Total programs: {len(programs)}", ""]
    for status in STATUSES:
        if counts.get(status):
            lines.append(f"- {status}: {counts[status]}")
    if not programs:
        lines.append("- (queue is empty)")
    lines.append("")

    lines += ["## Active hunt", ""]
    hunting = [p for p in programs if p.get("status") == "hunting"]
    if not hunting:
        lines.append("- (no active hunt)")
    for p in hunting:
        hunt = p.get("hunt") or {}
        lines.append(f"- **{p.get('id')}** {p.get('name')} "
                     f"(started {hunt.get('started_at') or '?'}, "
                     f"hours so far: {hunt.get('hours', 0)})")
    lines.append("")

    lines += ["## Submissions awaiting", ""]
    awaiting = [p for p in programs
                if p.get("status") in ("submitted", "triaging", "accepted")]
    if not awaiting:
        lines.append("- (none awaiting)")
    for p in awaiting:
        sub = p.get("submission") or {}
        flags = []
        ack_due = parse_ts(sub.get("ack_due"))
        if ack_due is not None and ack_due < now:
            flags.append(f"**ACK OVERDUE** (ack_due {sub.get('ack_due')})")
        embargo = parse_ts(sub.get("embargo_until"))
        if embargo is not None and embargo <= now + timedelta(days=7):
            label = "EMBARGO PASSED" if embargo < now else "EMBARGO SOON"
            flags.append(f"**{label}** (embargo_until "
                         f"{sub.get('embargo_until')})")
        ref = sub.get("reference") or "no reference recorded"
        suffix = " — " + "; ".join(flags) if flags else ""
        lines.append(f"- **{p.get('id')}** {p.get('name')} "
                     f"[{p.get('status')}] ref: {ref}, "
                     f"submitted {sub.get('submitted_at') or '?'}{suffix}")
    lines.append("")

    accepted = counts.get("accepted", 0)
    rejected = counts.get("rejected", 0)
    total_hours = sum((p.get("hunt") or {}).get("hours") or 0
                      for p in programs
                      if isinstance((p.get("hunt") or {}).get("hours"),
                                    (int, float)))
    findings = Counter()
    rewards = Counter()
    for p in programs:
        for key in ("suspected", "confirmed", "submitted", "accepted",
                    "rejected"):
            val = (p.get("findings") or {}).get(key)
            if isinstance(val, (int, float)):
                findings[key] += val
        sub = p.get("submission") or {}
        if isinstance(sub.get("reward_amount"), (int, float)):
            rewards[sub.get("reward_currency") or "(unspecified)"] += \
                sub["reward_amount"]
    lines += ["## Analytics", "",
              f"- acceptance rate: {fmt_ratio(accepted, accepted + rejected)}"
              f" (accepted={accepted}, rejected={rejected})",
              f"- total hunt hours: {total_hours:g}",
              "- findings: " + ", ".join(
                  f"{k}={findings.get(k, 0):g}" for k in
                  ("suspected", "confirmed", "submitted", "accepted",
                   "rejected")),
              f"- suspected->confirmed: "
              f"{fmt_ratio(findings['confirmed'], findings['suspected'])}; "
              f"confirmed->accepted: "
              f"{fmt_ratio(findings['accepted'], findings['confirmed'])}"]
    if rewards:
        lines.append("- rewards: " + ", ".join(
            f"{amount:g} {currency}"
            for currency, amount in sorted(rewards.items())))
    else:
        lines.append("- rewards: (none recorded)")
    lines += ["", "## Next step", "",
              "- TODO: operator/agent to fill in the next concrete step.",
              ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate a markdown daily digest from pipeline state.")
    parser.add_argument("--state-dir", default="./state",
                        help="state directory (default ./state)")
    parser.add_argument("--date", default=None,
                        help="digest date YYYY-MM-DD (default today, UTC)")
    parser.add_argument("--out", default=None,
                        help="write digest to this file instead of stdout")
    args = parser.parse_args(argv)

    digest_date = args.date or datetime.now(timezone.utc).date().isoformat()
    try:
        date.fromisoformat(digest_date)
    except ValueError:
        print(f"error: --date must be YYYY-MM-DD, got {digest_date!r}",
              file=sys.stderr)
        return 1
    text = build_digest(args.state_dir, digest_date)
    if args.out:
        out = Path(args.out)
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
        except OSError as exc:
            print(f"error: cannot write {out}: {exc}", file=sys.stderr)
            return 1
        print(f"digest written to {out}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
