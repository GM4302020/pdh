"""reference implementation: the format-independent migration pipeline (synthetic data only).

The decoder here is a deliberately synthetic, test-only legacy format named
SYNTHETIC-LEGACY-TEST-ONLY. It is not PDH1 and proves nothing about PDH1; it only
exercises the safe migration sequence of MIGRATION-PDH1.md section 2 and the
fixture kinds listed in its section 4.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
import uuid
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from pdh_migration import (
    LEGACY_EXTENSION, MappedSection, MigrationError, MigrationLimits, commit_migration, prepare_migration,
)
from pdh_portable import read_portable_package
from pdh_reference import AuthenticationError

MARKER = b"SYNLEG01"


def _key(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2 ** 12, r=8, p=1, dklen=32)


def build_legacy(document: object, password: str, *, raw: bytes | None = None) -> bytes:
    salt, nonce = os.urandom(16), os.urandom(12)
    plaintext = raw if raw is not None else json.dumps(document).encode("utf-8")
    return MARKER + salt + nonce + AESGCM(_key(password, salt)).encrypt(nonce, zlib.compress(plaintext), MARKER)


class SyntheticLegacyDecoder:
    name = "SYNTHETIC-LEGACY-TEST-ONLY"

    def __init__(self) -> None:
        self.decrypt_calls = 0

    def detect(self, data: bytes) -> bool:
        return data[:8] == MARKER

    def decrypt(self, data: bytes, password: str, limits: MigrationLimits) -> bytes:
        self.decrypt_calls += 1
        if len(data) < 8 + 16 + 12 + 16:
            raise AuthenticationError("truncated")
        salt, nonce, ciphertext = data[8:24], data[24:36], data[36:]
        try:
            compressed = AESGCM(_key(password, salt)).decrypt(nonce, ciphertext, MARKER)
        except InvalidTag:
            raise AuthenticationError("authentication failed") from None
        inflater = zlib.decompressobj()
        plaintext = inflater.decompress(compressed, limits.max_plaintext_bytes + 1)
        if len(plaintext) > limits.max_plaintext_bytes or inflater.unconsumed_tail:
            raise MigrationError("legacy: plaintext size limit exceeded")
        return plaintext


class SyntheticMapper:
    def map_section(self, name: str, value: object) -> MappedSection | None:
        if name == "notes":
            records = [{"type": "urn:pdh:record-type:knowledge-note", "title": item["title"],
                        "content": [{"media_type": "text/plain", "value": item["text"]}]}
                       for item in value if isinstance(item, dict) and "title" in item and "text" in item]
            return MappedSection(records=records, rejected=len(value) - len(records))
        if name == "tasks":
            records = [{"type": "urn:pdh:record-type:task", "title": item["title"],
                        "content": [{"media_type": "application/json", "value": {"status": "open", "priority": "normal"}}]}
                       for item in value if not item.get("ui_only")]
            return MappedSection(records=records, omitted=len(value) - len(records))
        return None


class OverflowingDecoder(SyntheticLegacyDecoder):
    """A faulty test-only decoder that ignores the plaintext limit."""

    def decrypt(self, data: bytes, password: str, limits: MigrationLimits) -> bytes:
        return json.dumps({"theme": "a" * (limits.max_plaintext_bytes + 1)}).encode("utf-8")


class FabricatingMapper:
    def map_section(self, name: str, value: object) -> MappedSection | None:
        return MappedSection(records=[{"type": "urn:pdh:record-type:knowledge-note", "revision": 3,
                                       "content": [{"media_type": "text/plain", "value": "synthetic"}]}])


LEGACY = {
    "notes": [{"title": "Synthetic note", "text": "Synthetic legacy text only."}, {"broken": True}],
    "tasks": [{"title": "Synthetic task"}, {"title": "Synthetic view state", "ui_only": True}],
    "theme": {"colour": "synthetic-blue"},
    "sync": {"device_token": "synthetic-not-a-real-token"},
}


def password() -> str:
    return "synthetic-" + uuid.uuid4().hex


class MigrationPipelineTests(unittest.TestCase):
    def test_a_confirmed_migration_becomes_a_readable_d152_package(self) -> None:
        legacy_password, package_passphrase = password(), password()
        proposal = prepare_migration(build_legacy(LEGACY, legacy_password), legacy_password,
                                     SyntheticLegacyDecoder(), SyntheticMapper())
        package = commit_migration(proposal, proposal.confirmation_digest, package_passphrase)
        manifest, members, report = read_portable_package(package, package_passphrase)
        self.assertEqual(manifest, proposal.manifest)
        self.assertEqual(members, {})
        self.assertEqual(report["schema"], "PASS")

    def test_the_report_counts_mapped_preserved_omitted_and_rejected_values(self) -> None:
        secret = password()
        proposal = prepare_migration(build_legacy(LEGACY, secret), secret, SyntheticLegacyDecoder(), SyntheticMapper())
        self.assertEqual(proposal.report["totals"], {"mapped": 2, "preserved": 1, "omitted": 1, "rejected": 2})
        self.assertEqual(proposal.report["sections"]["sync"], {"mapped": 0, "preserved": 0, "omitted": 0, "rejected": 1})
        self.assertEqual(proposal.report["claims"],
                         {"importable": "NOT_CLAIMED", "lossless": "NOT_CLAIMED", "security": "NOT_CLAIMED"})
        self.assertTrue(proposal.report["requires_owner_confirmation"])

    def test_unknown_sections_are_preserved_and_secret_like_sections_are_not(self) -> None:
        secret = password()
        proposal = prepare_migration(build_legacy(LEGACY, secret), secret, SyntheticLegacyDecoder(), SyntheticMapper())
        extension = proposal.manifest["extensions"][LEGACY_EXTENSION]
        self.assertEqual(extension["preserved_sections"], {"theme": {"colour": "synthetic-blue"}})
        self.assertNotIn("synthetic-not-a-real-token", json.dumps(proposal.manifest))

    def test_every_record_starts_at_revision_one_without_fabricated_history(self) -> None:
        secret = password()
        proposal = prepare_migration(build_legacy(LEGACY, secret), secret, SyntheticLegacyDecoder(), SyntheticMapper())
        self.assertEqual(proposal.manifest["record_revisions"], [])
        for record in proposal.manifest["records"]:
            self.assertEqual((record["revision"], record["change_kind"]), (1, "create"))
            self.assertNotIn("parent_revision_id", record)
            self.assertEqual(record["provenance"]["source_type"], "imported")

    def test_a_mapper_cannot_fabricate_history(self) -> None:
        secret = password()
        with self.assertRaisesRegex(MigrationError, "must not set identity or revision history"):
            prepare_migration(build_legacy({"notes": []}, secret), secret, SyntheticLegacyDecoder(), FabricatingMapper())

    def test_an_unknown_marker_never_reaches_the_decoder(self) -> None:
        decoder = SyntheticLegacyDecoder()
        with self.assertRaisesRegex(MigrationError, "marker not recognized"):
            prepare_migration(b"NOTLEG01" + bytes(64), password(), decoder, SyntheticMapper())
        self.assertEqual(decoder.decrypt_calls, 0)

    def test_oversized_input_is_rejected_before_detection(self) -> None:
        decoder = SyntheticLegacyDecoder()
        with self.assertRaisesRegex(MigrationError, "input size limit"):
            prepare_migration(MARKER + bytes(200), password(), decoder, SyntheticMapper(),
                              limits=MigrationLimits(max_input_bytes=100))
        self.assertEqual(decoder.decrypt_calls, 0)

    def test_wrong_password_modified_and_truncated_inputs_give_no_plaintext(self) -> None:
        secret = password()
        legacy = build_legacy(LEGACY, secret)
        modified_header = legacy[:10] + bytes([legacy[10] ^ 1]) + legacy[11:]
        modified_ciphertext = legacy[:-1] + bytes([legacy[-1] ^ 1])
        for label, data, used in (("wrong password", legacy, password()), ("modified header", modified_header, secret),
                                  ("modified ciphertext", modified_ciphertext, secret), ("truncated", legacy[:30], secret)):
            with self.subTest(case=label):
                with self.assertRaisesRegex(AuthenticationError, "^legacy authentication failed$") as caught:
                    prepare_migration(data, used, SyntheticLegacyDecoder(), SyntheticMapper())
                self.assertIsNone(caught.exception.__cause__)
                self.assertTrue(caught.exception.__suppress_context__)

    def test_excessive_decompression_is_stopped(self) -> None:
        secret = password()
        bomb = build_legacy(None, secret, raw=b"{\"notes\": \"" + b"a" * 2_000_000 + b"\"}")
        with self.assertRaisesRegex(MigrationError, "plaintext size limit"):
            prepare_migration(bomb, secret, SyntheticLegacyDecoder(), SyntheticMapper(),
                              limits=MigrationLimits(max_plaintext_bytes=100_000))

    def test_the_pipeline_caps_plaintext_even_when_a_decoder_does_not(self) -> None:
        secret = password()
        with self.assertRaisesRegex(MigrationError, "plaintext size limit"):
            prepare_migration(build_legacy(LEGACY, secret), secret, OverflowingDecoder(), SyntheticMapper(),
                              limits=MigrationLimits(max_plaintext_bytes=1_000))

    def test_nesting_node_and_duplicate_key_limits(self) -> None:
        secret = password()
        deep = build_legacy(None, secret, raw=b"{\"notes\": " + b"[" * 100 + b"]" * 100 + b"}")
        with self.assertRaisesRegex(MigrationError, "nesting limit"):
            prepare_migration(deep, secret, SyntheticLegacyDecoder(), SyntheticMapper())
        wide = build_legacy({"theme": list(range(50))}, secret)
        with self.assertRaisesRegex(MigrationError, "node limit"):
            prepare_migration(wide, secret, SyntheticLegacyDecoder(), SyntheticMapper(),
                              limits=MigrationLimits(max_nodes=20))
        duplicate = build_legacy(None, secret, raw=b"{\"theme\": 1, \"theme\": 2}")
        with self.assertRaisesRegex(MigrationError, "duplicate keys"):
            prepare_migration(duplicate, secret, SyntheticLegacyDecoder(), SyntheticMapper())

    def test_a_non_object_document_or_nothing_mappable_is_rejected(self) -> None:
        secret = password()
        with self.assertRaisesRegex(MigrationError, "top-level value must be an object"):
            prepare_migration(build_legacy([1, 2], secret), secret, SyntheticLegacyDecoder(), SyntheticMapper())
        with self.assertRaisesRegex(MigrationError, "no record could be mapped"):
            prepare_migration(build_legacy({"theme": {}}, secret), secret, SyntheticLegacyDecoder(), SyntheticMapper())

    def test_commit_requires_the_owner_confirmation_of_this_exact_proposal(self) -> None:
        secret = password()
        proposal = prepare_migration(build_legacy(LEGACY, secret), secret, SyntheticLegacyDecoder(), SyntheticMapper())
        with self.assertRaisesRegex(MigrationError, "does not match this proposal"):
            commit_migration(proposal, "0" * 64, password())
        confirmed = proposal.confirmation_digest
        proposal.manifest["records"][0]["title"] = "Changed after the report"
        with self.assertRaisesRegex(MigrationError, "does not match this proposal"):
            commit_migration(proposal, confirmed, password())

    def test_errors_never_carry_plaintext_or_the_password(self) -> None:
        secret = password()
        marker = "synthetic-marker-" + uuid.uuid4().hex
        broken = build_legacy(None, secret, raw=("{\"notes\": \"" + marker + "\", ").encode("utf-8"))
        with self.assertRaises(MigrationError) as caught:
            prepare_migration(broken, secret, SyntheticLegacyDecoder(), SyntheticMapper())
        self.assertNotIn(marker, str(caught.exception))
        self.assertNotIn(secret, str(caught.exception))
        self.assertIsNone(caught.exception.__cause__)
        self.assertTrue(caught.exception.__suppress_context__)

    def test_the_whole_migration_writes_no_file(self) -> None:
        secret = password()
        legacy = build_legacy(LEGACY, secret)
        previous = Path.cwd()
        with tempfile.TemporaryDirectory() as temporary:
            os.chdir(temporary)
            try:
                proposal = prepare_migration(legacy, secret, SyntheticLegacyDecoder(), SyntheticMapper())
                commit_migration(proposal, proposal.confirmation_digest, password())
                self.assertEqual(list(Path(temporary).iterdir()), [])
            finally:
                os.chdir(previous)


if __name__ == "__main__":
    unittest.main()
