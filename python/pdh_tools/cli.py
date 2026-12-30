"""Command line: `pdh validate MANIFEST.json [--member-root DIR]`, `pdh header FILE.json`, `pdh grant FILE.json`."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from pdh_tools import FORMAT_VERSION, __version__

HERE = Path(__file__).resolve().parent
TOOLS = {
    "validate": HERE / "core" / "tools" / "validate.py",
    "header": HERE / "security" / "tools" / "validate_secure_header.py",
    "grant": HERE / "security" / "tools" / "validate_sharing_grant.py",
}
USAGE = """usage: pdh <command> [arguments]

commands:
  validate MANIFEST.json [--member-root DIR]   validate a PDH Portable Data manifest
  header FILE.json                             validate a pdh-secure-1 secure header
  grant FILE.json                              validate a sharing grant
  version                                      print the tool and format versions
"""


def _load(path: Path):
    spec = importlib.util.spec_from_file_location("pdh_tools_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"-h", "--help", "help"}:
        print(USAGE)
        return 0 if args else 2
    command, rest = args[0], args[1:]
    if command == "version":
        print(f"pdh-tools {__version__} (PDH Portable Data {FORMAT_VERSION})")
        return 0
    if command not in TOOLS:
        print(USAGE)
        return 2
    module = _load(TOOLS[command])
    if command == "validate":
        return int(module.main(rest) or 0)
    sys.argv = [f"pdh {command}", *rest]
    return int(module.main() or 0)


if __name__ == "__main__":
    sys.exit(main())
