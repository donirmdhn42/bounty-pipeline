#!/usr/bin/env python3
"""Validate the bounty-pipeline skill repository.

Checks, based on the Agent Skills specification (https://agentskills.io/):

- SKILL.md exists and starts with YAML frontmatter.
- Frontmatter `name` is 1-64 chars of lowercase letters, numbers, and
  hyphens, and matches the repository directory name.
- Frontmatter `description` is non-empty and at most 1024 characters.
- Relative Markdown links in SKILL.md, README.md, references/*.md,
  templates/*.md, and examples/*.md resolve to files that exist.
- Required references, templates, examples, and scripts exist.
- JSON files under references/ and examples/ parse.
- Python scripts under scripts/ compile.
- No file in the repository is empty (excluding .git).

Usage:
    python3 validate_skill.py [repo-root]

repo-root defaults to the parent directory of this script. Prints one
PASS/FAIL line per check and exits non-zero if any check fails. A missing
SKILL.md or README.md is reported as a failure, not skipped silently.
"""

import json
import py_compile
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9-]{1,64}$")
LINK_RE = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


class Results:
    def __init__(self):
        self.failures = 0

    def check(self, ok, label, detail=""):
        status = "PASS" if ok else "FAIL"
        line = f"[{status}] {label}"
        if detail:
            line += f" — {detail}"
        print(line)
        if not ok:
            self.failures += 1
        return ok


def parse_frontmatter(text):
    """Return dict of simple `key: value` pairs from YAML frontmatter."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    fields = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if match:
            value = match.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            fields[match.group(1)] = value
    return None  # opening --- without a closing one


def check_skill_md(root, results):
    skill_md = root / "SKILL.md"
    if not results.check(skill_md.is_file(), "SKILL.md exists", str(skill_md)):
        return
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    fields = parse_frontmatter(text)
    if not results.check(fields is not None,
                         "SKILL.md has YAML frontmatter"):
        return

    name = fields.get("name", "")
    results.check(bool(NAME_RE.match(name)),
                  "frontmatter name format",
                  f"name={name!r} (lowercase letters, numbers, hyphens; <=64 chars)")
    results.check(name == root.name,
                  "frontmatter name matches directory name",
                  f"name={name!r}, directory={root.name!r}")

    description = fields.get("description", "")
    results.check(0 < len(description) <= 1024,
                  "frontmatter description length",
                  f"{len(description)} chars (must be 1-1024)")


def check_links(root, results):
    sources = [root / "SKILL.md", root / "README.md"]
    for sub in ("references", "templates", "examples"):
        directory = root / sub
        if directory.is_dir():
            sources.extend(sorted(directory.glob("*.md")))

    for source in sources:
        label = f"links in {source.relative_to(root)}"
        if not source.is_file():
            results.check(False, label, "file missing, links not checked")
            continue
        text = source.read_text(encoding="utf-8", errors="replace")
        broken = []
        checked = 0
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            checked += 1
            if not (source.parent / path_part).exists():
                broken.append(target)
        results.check(not broken, label,
                      f"{checked} relative link(s) checked"
                      + (f"; broken: {', '.join(broken)}" if broken else ""))


def check_no_empty_files(root, results):
    empty = []
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts:
            continue
        if path.is_file() and path.stat().st_size == 0:
            empty.append(str(path.relative_to(root)))
    results.check(not empty, "no empty files",
                  "empty: " + ", ".join(empty) if empty else "all files non-empty")


REQUIRED_FILES = [
    "references/core-loop.md",
    "references/program-discovery.md",
    "references/vetting.md",
    "references/ranking.md",
    "references/state.md",
    "references/state-schema.json",
    "references/gates.md",
    "references/scheduling.md",
    "references/lifecycle.md",
    "references/analytics.md",
    "references/further-reading.md",
    "templates/daily-digest.md",
    "templates/program-queue.md",
    "templates/vetting-record.md",
    "examples/daily-digest-example.md",
    "examples/queue-example.json",
    "scripts/check_tools.py",
    "scripts/queue.py",
    "scripts/digest.py",
    "scripts/discover.py",
    "scripts/approvals.py",
    "scripts/validate_skill.py",
]


def check_required_files(root, results):
    missing = [rel for rel in REQUIRED_FILES if not (root / rel).is_file()]
    results.check(not missing, "required files exist",
                  "missing: " + ", ".join(missing) if missing
                  else f"{len(REQUIRED_FILES)} required file(s) present")


def check_json_files(root, results):
    bad = []
    checked = 0
    for sub in ("references", "examples"):
        directory = root / sub
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.json")):
            checked += 1
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                bad.append(f"{path.relative_to(root)}: {exc}")
    results.check(not bad, "JSON files parse",
                  f"{checked} JSON file(s) checked"
                  + ("; bad: " + "; ".join(bad) if bad else ""))


def check_scripts_compile(root, results):
    bad = []
    checked = 0
    scripts = root / "scripts"
    if scripts.is_dir():
        for path in sorted(scripts.glob("*.py")):
            checked += 1
            try:
                py_compile.compile(str(path), doraise=True)
            except py_compile.PyCompileError as exc:
                bad.append(f"{path.name}: {exc.msg}")
    results.check(not bad, "scripts compile",
                  f"{checked} script(s) checked"
                  + ("; bad: " + "; ".join(bad) if bad else ""))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) > 1:
        print(__doc__)
        return 2
    root = Path(argv[0]).resolve() if argv else Path(__file__).resolve().parent.parent
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2

    print(f"Validating skill repository: {root}")
    results = Results()
    check_skill_md(root, results)
    check_links(root, results)
    check_required_files(root, results)
    check_json_files(root, results)
    check_scripts_compile(root, results)
    check_no_empty_files(root, results)

    if results.failures:
        print(f"\n{results.failures} check(s) failed.")
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
