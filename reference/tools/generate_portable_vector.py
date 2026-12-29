"""Generate the committed public synthetic portable-data interoperability vector 002.

The manifest and attachment are the PDH core review baseline 1 `self-contained`
example. The random stream is public and deterministic, and differs from vector
001, so both vectors have distinct package and envelope identifiers.
"""

from __future__ import annotations

import base64
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pdh_portable import DRAFT_ROOT, write_portable_package

PUBLIC_TEST_PASSPHRASE = "PDH-TEST-VECTOR-ONLY-DO-NOT-USE-02"
EXAMPLE = DRAFT_ROOT / "examples" / "self-contained.json"


def deterministic_random() -> callable:
    offset = 0
    stream = bytes(range(101, 201))

    def take(length: int) -> bytes:
        nonlocal offset
        result = stream[offset:offset + length]
        if len(result) != length:
            raise ValueError("public test byte stream is exhausted")
        offset += length
        return result

    return take


def example_inputs() -> tuple[dict[str, object], dict[str, bytes]]:
    manifest = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    members = {
        attachment["member_path"]: (EXAMPLE.parent / attachment["member_path"]).read_bytes()
        for attachment in manifest["attachments"]
        if attachment["disposition"] == "embedded"
    }
    return manifest, members


def vector_document() -> dict[str, object]:
    manifest, members = example_inputs()
    package = write_portable_package(manifest, members, PUBLIC_TEST_PASSPHRASE, random_bytes=deterministic_random())
    return {
        "vector_id": "pdh-secure-1-portable-002",
        "warning": "Public synthetic test material only. Never use in an application.",
        "source": "core review baseline 1, examples/self-contained.json",
        "public_test_passphrase": PUBLIC_TEST_PASSPHRASE,
        "package_base64": base64.b64encode(package).decode("ascii"),
        "package_sha256": hashlib.sha256(package).hexdigest(),
        "expected_manifest": manifest,
        "expected_members_base64": {path: base64.b64encode(data).decode("ascii") for path, data in sorted(members.items())},
    }


if __name__ == "__main__":
    print(json.dumps(vector_document(), sort_keys=True, indent=2))
