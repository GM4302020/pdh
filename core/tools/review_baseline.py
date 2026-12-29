"""Compute, check, or write the PDH core review baseline digest list.

The list covers every file of this synthetic draft except caches and the list
itself. Text files are hashed with LF line endings so the digest does not depend
on a checkout's line-ending setting. Other files are hashed byte for byte.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = ROOT / "REVIEW-BASELINE.json"
SCHEMA_PATH = ROOT / "schema" / "pdh-package-0.1.schema.json"
TEXT_SUFFIXES = {".md", ".json", ".py"}
BASELINE_NUMBER = 1
FROZEN_ON = "29 Nov 2026"


def listed_files():
    found = []
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if not path.is_file() or path == BASELINE_PATH or path.suffix == ".pyc":
            continue
        if any(part == "__pycache__" or part.startswith(".") for part in relative.parts):
            continue
        found.append(relative.as_posix())
    return sorted(found)


def digest(relative):
    data = (ROOT / relative).read_bytes()
    if Path(relative).suffix in TEXT_SUFFIXES:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def compute():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return {
        "baseline": BASELINE_NUMBER,
        "frozen_on": FROZEN_ON,
        "card": "core review",
        "format_version": schema["properties"]["format_version"]["const"],
        "normalization": "SHA-256; .md, .json and .py hashed with LF line endings; other files byte for byte",
        "files": {relative: digest(relative) for relative in listed_files()},
    }


def recorded():
    return json.loads(BASELINE_PATH.read_text(encoding="utf-8"))


def differences(expected, actual):
    expected_files, actual_files = expected["files"], actual["files"]
    return {
        "changed": sorted(path for path in expected_files.keys() & actual_files.keys() if expected_files[path] != actual_files[path]),
        "missing": sorted(expected_files.keys() - actual_files.keys()),
        "unlisted": sorted(actual_files.keys() - expected_files.keys()),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="write the computed list to REVIEW-BASELINE.json")
    arguments = parser.parse_args(argv)
    actual = compute()
    if arguments.write:
        BASELINE_PATH.write_bytes((json.dumps(actual, indent=2) + "\n").encode("utf-8"))
        print(f"WROTE baseline {actual['baseline']}: {len(actual['files'])} files, format {actual['format_version']}")
        return 0
    found = differences(recorded(), actual)
    if any(found.values()):
        print("FAIL: the frozen review file set changed; record a new numbered baseline in REVIEW.md first")
        for kind, paths in found.items():
            for path in paths:
                print(f"  {kind}: {path}")
        return 1
    print(f"PASS: baseline {actual['baseline']} unchanged ({len(actual['files'])} files, format {actual['format_version']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
