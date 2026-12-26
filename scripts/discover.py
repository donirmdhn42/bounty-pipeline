#!/usr/bin/env python3
"""Discover candidate bounty programs from public directories (stdlib only).

Usage:
    discover.py --list-sources
    discover.py [--state-dir DIR] fetch --source bugcrowd|yeswehack
                                        [--saved FILE] [--add]
    discover.py [--state-dir DIR] --from-file candidates.json
                                        [--saved FILE] [--add]

Read-only discovery: this script never submits a report, never authorizes
testing, and never logs in. HTML sources are listed for manual review only;
only the two JSON sources (Bugcrowd, YesWeHack) are fetched, with one
request, an honest User-Agent, and a timeout. HTTP 429 or a block stops
the run with a clear message. If <state-dir>/PAUSED exists, fetch is
refused. Candidates are printed as JSON [{name, source, policy_url,
found_at, reason}]; with --add they enter the queue as candidates with
dedupe, and added/skipped counts are reported.

--saved points to a saved-searches JSON file {"keywords": [...],
"categories": [...]} applied client-side: keywords must match
name/reason/policy_url (any), categories must match the candidate's
category field (any) when present in the filter.
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER_AGENT = "bounty-pipeline-discovery/1.0 (read-only program discovery)"
TIMEOUT_SECONDS = 15

# Registry verified live 2026-12-26. HTML sources are manual-review only.
SOURCES = {
    "hackerone": {
        "url": "https://hackerone.com/directory/programs",
        "format": "html", "mode": "manual",
        "note": "program directory; review manually",
    },
    "bugcrowd": {
        "url": "https://bugcrowd.com/engagements.json",
        "format": "json", "mode": "fetch",
        "note": "engagements list; briefUrl gives the policy URL",
    },
    "intigriti": {
        "url": "https://www.intigriti.com/programs",
        "format": "html", "mode": "manual",
        "note": "program list; review manually",
    },
    "yeswehack": {
        "url": "https://api.yeswehack.com/programs",
        "format": "json", "mode": "fetch",
        "note": "programs API; detail URL unverified, so policy_url is "
                "left empty until vetting (slug kept in reason)",
    },
    "cantina": {
        "url": "https://cantina.xyz/competitions",
        "format": "html", "mode": "manual",
        "note": "competitions; review manually",
    },
    "sherlock": {
        "url": "https://audits.sherlock.xyz",
        "format": "html", "mode": "manual",
        "note": "audit contests; review manually",
    },
    "disclose": {
        "url": "https://directory.disclose.io",
        "format": "html", "mode": "manual",
        "note": "disclosure directory; review manually",
    },
}


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def list_sources():
    for name, info in SOURCES.items():
        print(f"{name}\t{info['format']}\t{info['mode']}\t{info['url']}\t"
              f"{info['note']}")
    return 0


def fetch_json(url):
    """One GET request; raise SystemExit with a clear message on failure."""
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT,
                      "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request,
                                    timeout=TIMEOUT_SECONDS) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise SystemExit("error: HTTP 429 rate-limited; stopping, "
                             "do not retry aggressively")
        if exc.code in (401, 403):
            raise SystemExit(f"error: HTTP {exc.code} blocked/forbidden; "
                             "stopping (no bypass attempted)")
        raise SystemExit(f"error: HTTP {exc.code} fetching {url}")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SystemExit(f"error: fetch failed for {url}: {exc}")
    try:
        return json.loads(body.decode("utf-8", errors="replace"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"error: response from {url} is not valid JSON: "
                         f"{exc}")


def parse_bugcrowd(payload):
    engagements = payload.get("engagements") if isinstance(payload, dict) \
        else payload
    if not isinstance(engagements, list):
        raise SystemExit("error: unexpected Bugcrowd payload "
                         "(no engagements list)")
    candidates = []
    for item in engagements:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        brief = item.get("briefUrl") or ""
        if brief.startswith("http://") or brief.startswith("https://"):
            policy_url = brief
        elif brief:
            policy_url = "https://bugcrowd.com" + (
                brief if brief.startswith("/") else "/" + brief)
        else:
            policy_url = ""
        reason = "Discovered via Bugcrowd engagements.json"
        reward = item.get("rewardSummary")
        if isinstance(reward, dict):
            reward = reward.get("summary") or reward.get(
                "compensationSummary")
        if reward:
            reason += f"; rewards: {reward}"
        candidates.append({
            "name": item["name"], "source": "bugcrowd",
            "policy_url": policy_url, "found_at": now_iso(),
            "reason": reason,
        })
    return candidates


def parse_yeswehack(payload):
    items = payload.get("items") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        raise SystemExit("error: unexpected YesWeHack payload "
                         "(no items list)")
    candidates = []
    for item in items:
        if not isinstance(item, dict):
            continue
        name = item.get("title") or item.get("name")
        if not name:
            continue
        slug = item.get("slug") or ""
        # Detail URL pattern is unverified: never fabricate a policy_url.
        # The slug from the payload is kept in reason for vetting only.
        reason = ("Discovered via YesWeHack API; verify the program page "
                  "and policy URL during vetting")
        if slug:
            reason += f" (slug: {slug})"
        candidates.append({
            "name": name, "source": "yeswehack",
            "policy_url": "", "found_at": now_iso(), "reason": reason,
        })
    return candidates


def load_saved_filter(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"error: cannot read saved searches {path}: {exc}")
    if not isinstance(data, dict):
        raise SystemExit(f"error: {path} must be "
                         "{\"keywords\": [...], \"categories\": [...]}")
    keywords = [str(k).lower() for k in data.get("keywords", []) if k]
    categories = [str(c).lower() for c in data.get("categories", []) if c]
    return keywords, categories


def apply_saved_filter(candidates, keywords, categories):
    kept = []
    for cand in candidates:
        if keywords:
            haystack = " ".join(str(cand.get(k) or "") for k in
                                ("name", "reason", "policy_url")).lower()
            if not any(k in haystack for k in keywords):
                continue
        if categories:
            category = str(cand.get("category") or "").lower()
            if category not in categories:
                continue
        kept.append(cand)
    return kept


def normalize_text(value):
    return re.sub(r"[^a-z0-9]+", "", (value or "").lower())


def normalize_url(value):
    url = (value or "").strip().lower()
    url = re.sub(r"^https?://", "", url)
    url = re.sub(r"^www\.", "", url)
    return url.rstrip("/")


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-") \
        or "program"


def add_to_queue(state_dir, candidates):
    """Insert candidates into queue.json with dedupe; report added/skipped."""
    state = Path(state_dir)
    state.mkdir(parents=True, exist_ok=True)
    qpath = state / "queue.json"
    if qpath.exists():
        try:
            data = json.loads(qpath.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise SystemExit(f"error: cannot read {qpath}: {exc}")
        if not isinstance(data, dict) or not isinstance(
                data.get("programs"), list):
            raise SystemExit(f"error: {qpath} is not a valid queue file")
    else:
        data = {"version": 1, "programs": []}
    programs = data["programs"]
    added, skipped = [], []
    for cand in candidates:
        name = cand.get("name") or ""
        if not name:
            skipped.append({"name": name, "why": "missing name"})
            continue
        dup = None
        for entry in programs:
            if normalize_text(entry.get("name")) == normalize_text(name):
                dup = entry
                break
            cand_url = normalize_url(cand.get("policy_url"))
            if cand_url and normalize_url(entry.get("policy_url")) == cand_url:
                dup = entry
                break
        if dup is not None:
            skipped.append({"name": name,
                            "why": f"duplicate of {dup.get('id')}"})
            continue
        ts = cand.get("found_at") or now_iso()
        entry = {
            "id": slugify(name),
            "name": name,
            "source": cand.get("source") or "",
            "policy_url": cand.get("policy_url") or "",
            "organization": cand.get("organization") or "",
            "category": cand.get("category") or "",
            "status": "candidate",
            "score": None,
            "scored_at": None,
            "reason": cand.get("reason") or "",
            "found_at": ts,
            "updated_at": ts,
            "history": [{"date": ts, "event": "added",
                         "note": cand.get("reason")
                         or "added via discover"}],
            "hunt": {"started_at": None, "ended_at": None, "hours": 0},
            "findings": {"suspected": 0, "confirmed": 0, "submitted": 0,
                         "accepted": 0, "rejected": 0},
            "submission": {"reference": None, "submitted_at": None,
                           "ack_due": None, "embargo_until": None,
                           "outcome": None, "reward_amount": None,
                           "reward_currency": None},
            "approval_needed": None,
        }
        taken = {e.get("id") for e in programs}
        base, i = entry["id"], 2
        while entry["id"] in taken:
            entry["id"] = f"{base}-{i}"
            i += 1
        programs.append(entry)
        added.append(entry["id"])
    tmp = qpath.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    tmp.replace(qpath)
    print(json.dumps({"added": added, "skipped": skipped,
                      "added_count": len(added),
                      "skipped_count": len(skipped)}, indent=2))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Read-only discovery of candidate bounty programs. "
                    "Never submits or authorizes anything.")
    parser.add_argument("--state-dir", default="./state",
                        help="state directory (default ./state)")
    parser.add_argument("--list-sources", action="store_true",
                        help="list the verified source registry")
    parser.add_argument("--from-file", default=None, metavar="FILE",
                        help="read candidates JSON from a local file")
    parser.add_argument("--saved", default=None, metavar="FILE",
                        help="saved-searches JSON filter "
                             "({\"keywords\": [], \"categories\": []})")
    parser.add_argument("--add", action="store_true",
                        help="add candidates to the queue (dedupe applied)")
    sub = parser.add_subparsers(dest="command")
    fetch = sub.add_parser("fetch", help="fetch a JSON source (one request)")
    fetch.add_argument("--source", required=True,
                       choices=sorted(SOURCES),
                       help="source to fetch (bugcrowd|yeswehack)")
    fetch.add_argument("--state-dir", default=argparse.SUPPRESS)
    fetch.add_argument("--saved", default=argparse.SUPPRESS)
    fetch.add_argument("--add", action="store_true",
                       default=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.list_sources:
        return list_sources()

    if args.command == "fetch":
        info = SOURCES[args.source]
        if info["mode"] != "fetch":
            print(f"error: source '{args.source}' is {info['format']}/"
                  f"manual ({info['url']}); review it manually and feed "
                  "candidates via --from-file", file=sys.stderr)
            return 1
        if (Path(args.state_dir) / "PAUSED").exists():
            print(f"error: PAUSED flag present in {args.state_dir}; "
                  "discovery fetch refused while paused", file=sys.stderr)
            return 1
        payload = fetch_json(info["url"])
        candidates = (parse_bugcrowd(payload) if args.source == "bugcrowd"
                      else parse_yeswehack(payload))
    elif args.from_file:
        try:
            loaded = json.loads(Path(args.from_file).read_text(
                encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"error: cannot read {args.from_file}: {exc}",
                  file=sys.stderr)
            return 1
        if isinstance(loaded, dict):
            loaded = loaded.get("candidates", [])
        if not isinstance(loaded, list):
            print(f"error: {args.from_file} must contain a JSON list of "
                  "candidates", file=sys.stderr)
            return 1
        candidates = []
        for item in loaded:
            if not isinstance(item, dict) or not item.get("name"):
                print(f"warning: skipping malformed candidate {item!r}",
                      file=sys.stderr)
                continue
            cand = {
                "name": item["name"],
                "source": item.get("source") or "manual",
                "policy_url": item.get("policy_url") or "",
                "found_at": item.get("found_at") or now_iso(),
                "reason": item.get("reason") or "",
            }
            for extra in ("organization", "category"):
                if item.get(extra):
                    cand[extra] = item[extra]
            candidates.append(cand)
    else:
        parser.print_help(sys.stderr)
        print("error: pass --list-sources, fetch --source ..., or "
              "--from-file FILE", file=sys.stderr)
        return 1

    if args.saved:
        keywords, categories = load_saved_filter(args.saved)
        before = len(candidates)
        candidates = apply_saved_filter(candidates, keywords, categories)
        print(f"saved-search filter: {before} -> {len(candidates)} "
              "candidate(s)", file=sys.stderr)

    if args.add:
        return add_to_queue(args.state_dir, candidates)
    print(json.dumps(candidates, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
