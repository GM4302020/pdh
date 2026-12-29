"""Generate the committed public synthetic passphrase interoperability vector."""

from __future__ import annotations

import base64
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pdh_reference import create_package

PUBLIC_TEST_PASSPHRASE = "PDH-TEST-VECTOR-ONLY-DO-NOT-USE-01"
MANIFEST = {"format": "pdh-package", "format_version": "0.1.0-draft.3", "records": [{"id": "synthetic-vector-001", "title": "Synthetic vector only"}]}
ATTACHMENTS = [b"PDH synthetic attachment vector only"]


def deterministic_random() -> callable:
    offset = 0
    stream = bytes(range(1, 101))

    def take(length: int) -> bytes:
        nonlocal offset
        result = stream[offset:offset + length]
        if len(result) != length:
            raise ValueError("public test byte stream is exhausted")
        offset += length
        return result

    return take


def vector_document() -> dict[str, object]:
    package = create_package(MANIFEST, ATTACHMENTS, PUBLIC_TEST_PASSPHRASE, random_bytes=deterministic_random())
    return {
        "vector_id": "pdh-secure-1-passphrase-001",
        "warning": "Public synthetic test material only. Never use in an application.",
        "public_test_passphrase": PUBLIC_TEST_PASSPHRASE,
        "package_base64": base64.b64encode(package).decode("ascii"),
        "package_sha256": hashlib.sha256(package).hexdigest(),
        "expected_manifest": MANIFEST,
        "expected_attachment_base64": [base64.b64encode(item).decode("ascii") for item in ATTACHMENTS],
    }


if __name__ == "__main__":
    print(json.dumps(vector_document(), sort_keys=True, indent=2))
