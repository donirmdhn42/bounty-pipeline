#!/usr/bin/env python3
"""Report availability of tools used by bounty-pipeline (stdlib only).

Usage:
    check_tools.py [--preflight] [--skills-dir DIR] [--json]

Probes each tool on PATH with a safe version flag and a 5-second timeout.
Nothing is installed, downloaded, or modified; missing tools are reported,
not fixed. Exit code is 0 for a plain report. With --preflight, the
companion exploit-researcher skill (../exploit-researcher/SKILL.md
relative to this skill) is required and its absence exits nonzero; the
solana-move-security companion is optional and only reported.
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

# group -> (note, [(tool, [version args]), ...])
GROUPS = {
    "Operations": (
        "pipeline plumbing",
        [("git", ["--version"]), ("python3", ["--version"]),
         ("curl", ["--version"]), ("jq", ["--version"])],
    ),
    "Web recon": (
        "companion: exploit-researcher skill methodology",
        [("subfinder", ["-version"]), ("httpx", ["-version"]),
         ("katana", ["-version"]), ("gau", ["--version"]),
         ("ffuf", ["-V"]), ("arjun", ["--version"]),
         ("nuclei", ["-version"]), ("trufflehog", ["--version"]),
         ("amass", ["-version"])],
    ),
    "EVM": (
        "companion: exploit-researcher skill (contract audit / PoC)",
        [("forge", ["--version"]), ("cast", ["--version"])],
    ),
    "Solana/Move": (
        "companion: solana-move-security skill (optional)",
        [("solana", ["--version"]), ("anchor", ["--version"]),
         ("sui", ["--version"]), ("aptos", ["--version"])],
    ),
}

VERSION_TIMEOUT = 5


def probe(tool, version_args):
    path = shutil.which(tool)
    if not path:
        return {"tool": tool, "found": False, "path": None, "version": None}
    version = None
    try:
        proc = subprocess.run(
            [path] + version_args, capture_output=True, text=True,
            timeout=VERSION_TIMEOUT, stdin=subprocess.DEVNULL)
        output = (proc.stdout or "") + (proc.stderr or "")
        for line in output.splitlines():
            if line.strip():
                version = line.strip()[:120]
                break
    except (subprocess.TimeoutExpired, OSError) as exc:
        version = f"(version probe failed: {exc.__class__.__name__})"
    return {"tool": tool, "found": True, "path": path, "version": version}


def companion_status(skills_dir):
    skills = Path(skills_dir)
    required = skills / "exploit-researcher" / "SKILL.md"
    optional = skills / "solana-move-security" / "SKILL.md"
    return {
        "exploit-researcher": {
            "path": str(required), "present": required.is_file(),
            "required": True,
        },
        "solana-move-security": {
            "path": str(optional), "present": optional.is_file(),
            "required": False,
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Report tool availability; installs nothing.")
    parser.add_argument("--preflight", action="store_true",
                        help="require the exploit-researcher companion "
                             "skill; exit nonzero if absent")
    parser.add_argument("--skills-dir", default=None,
                        help="directory containing companion skills "
                             "(default: parent of this skill)")
    parser.add_argument("--json", action="store_true",
                        help="emit the report as JSON")
    args = parser.parse_args(argv)

    if args.skills_dir:
        skills_dir = Path(args.skills_dir)
    else:
        # scripts/ -> bounty-pipeline/ -> skills root holding companions
        skills_dir = Path(__file__).resolve().parent.parent.parent
    companions = companion_status(skills_dir)

    report = {"groups": {}, "companions": companions}
    for group, (note, tools) in GROUPS.items():
        report["groups"][group] = {
            "note": note,
            "tools": [probe(tool, vargs) for tool, vargs in tools],
        }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for group, data in report["groups"].items():
            print(f"{group} ({data['note']}):")
            for entry in data["tools"]:
                if entry["found"]:
                    print(f"  ok      {entry['tool']}\t"
                          f"{entry['version'] or '(no version output)'}")
                else:
                    print(f"  missing {entry['tool']}")
        print("Companion skills:")
        for name, info in companions.items():
            requirement = "required" if info["required"] else "optional"
            state = "present" if info["present"] else "ABSENT"
            print(f"  {state:7} {name} ({requirement}): {info['path']}")

    if args.preflight and not companions["exploit-researcher"]["present"]:
        print("error: preflight failed: required companion skill "
              "exploit-researcher not found at "
              f"{companions['exploit-researcher']['path']}",
              file=sys.stderr)
        return 1
    if args.preflight:
        print("preflight ok: exploit-researcher companion present"
              + ("" if companions["solana-move-security"]["present"]
                 else " (solana-move-security absent; optional)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
