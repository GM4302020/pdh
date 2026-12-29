from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import sys
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VECTOR_PATH = ROOT / "test-vectors" / "pdh-secure-1-passphrase-001.json"
VECTOR_GENERATOR = ROOT / "tools" / "generate_passphrase_vector.py"
sys.path.insert(0, str(ROOT / "src"))

from pdh_reference import (
    AuthenticationError,
    FormatError,
    UnsupportedEnvelopeError,
    _select_passphrase_envelope,
    create_package,
    open_package,
)


class PDHReferenceTests(unittest.TestCase):
    def manifest(self) -> dict[str, object]:
        return {"format": "pdh-package", "format_version": "0.1.0-draft.3", "records": []}

    def passphrase(self) -> str:
        return "synthetic-" + uuid.uuid4().hex

    def test_round_trip_keeps_manifest_and_attachment_in_memory(self) -> None:
        manifest, attachment, passphrase = self.manifest(), b"synthetic attachment only", self.passphrase()
        package = create_package(manifest, [attachment], passphrase)
        opened_manifest, opened_attachments = open_package(package, passphrase)
        self.assertEqual(opened_manifest, manifest)
        self.assertEqual(opened_attachments, [attachment])

    def test_wrong_passphrase_reveals_no_plaintext(self) -> None:
        package = create_package(self.manifest(), [], self.passphrase())
        with self.assertRaisesRegex(AuthenticationError, "authentication failed"):
            open_package(package, self.passphrase())

    def test_valid_but_substituted_header_fails_payload_authentication(self) -> None:
        passphrase = self.passphrase()
        package = create_package(self.manifest(), [], passphrase)
        size = int.from_bytes(package[9:13], "big")
        header = json.loads(package[13:13 + size])
        header["nonce_prefix"] = "ZyXwVuTsRq0"
        replacement = json.dumps(header, sort_keys=True, separators=(",", ":")).encode("ascii")
        self.assertEqual(len(replacement), size)
        tampered = package[:9] + len(replacement).to_bytes(4, "big") + replacement + package[13 + size:]
        with self.assertRaisesRegex(AuthenticationError, "authentication failed"):
            open_package(tampered, passphrase)

    def test_ciphertext_bit_flip_fails_authentication(self) -> None:
        passphrase = self.passphrase()
        package = bytearray(create_package(self.manifest(), [], passphrase))
        package[-1] ^= 1
        with self.assertRaisesRegex(AuthenticationError, "authentication failed"):
            open_package(bytes(package), passphrase)

    def test_multilingual_manifest_round_trips_as_canonical_json(self) -> None:
        passphrase = self.passphrase()
        manifest = {"title": "note-" + chr(0x0416), "notes": ["note-" + chr(0x65E5)]}
        package = create_package(manifest, [], passphrase)
        opened_manifest, opened_attachments = open_package(package, passphrase)
        self.assertEqual(opened_manifest, manifest)
        self.assertEqual(opened_attachments, [])

    def test_recipient_envelope_never_falls_back_to_a_weaker_path(self) -> None:
        header = {"envelopes": [{"recipient_type": "recipient", "hpke": {}}]}
        with self.assertRaisesRegex(UnsupportedEnvelopeError, "HPKE envelope"):
            _select_passphrase_envelope(header)

    def test_public_synthetic_vector_is_stable_and_decryptable(self) -> None:
        committed = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))
        spec = importlib.util.spec_from_file_location("pdh_vector_generator", VECTOR_GENERATOR)
        assert spec and spec.loader
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        self.assertEqual(generator.vector_document(), committed)
        package = base64.b64decode(committed["package_base64"])
        self.assertEqual(hashlib.sha256(package).hexdigest(), committed["package_sha256"])
        manifest, attachments = open_package(package, committed["public_test_passphrase"])
        self.assertEqual(manifest, committed["expected_manifest"])
        self.assertEqual(
            [base64.b64encode(item).decode("ascii") for item in attachments],
            committed["expected_attachment_base64"],
        )


if __name__ == "__main__":
    unittest.main()
