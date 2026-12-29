"""reference implementation: the reader/writer is compatible with the PDH core schema and profiles (synthetic data only)."""

from __future__ import annotations

import base64
import copy
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pdh_portable import DRAFT_ROOT, PortableDataError, read_portable_package, write_portable_package
from pdh_reference import AuthenticationError, create_package

EXAMPLES = DRAFT_ROOT / "examples"
PROFILE_EXAMPLES = ("self-contained.json", "excerpt.json", "references-only.json",
                    "taxonomy-and-relations.json", "revision-history.json")
VECTOR_PATH = ROOT / "test-vectors" / "pdh-secure-1-portable-002.json"
VECTOR_GENERATOR = ROOT / "tools" / "generate_portable_vector.py"
SECOND_ATTACHMENT = b"PDH synthetic second attachment only\n"


def example(name: str) -> dict[str, object]:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def embedded_members(manifest: dict[str, object]) -> dict[str, bytes]:
    return {
        attachment["member_path"]: (EXAMPLES / attachment["member_path"]).read_bytes()
        for attachment in manifest["attachments"]
        if attachment["disposition"] == "embedded"
    }


def passphrase() -> str:
    return "synthetic-" + uuid.uuid4().hex


def two_attachment_manifest() -> tuple[dict[str, object], dict[str, bytes]]:
    manifest = example("self-contained.json")
    members = embedded_members(manifest)
    second = copy.deepcopy(manifest["attachments"][0])
    second.update({
        "id": "00000000-0000-4000-8000-00000000d154",
        "member_path": "attachments/synthetic-second.txt",
        "byte_length": len(SECOND_ATTACHMENT),
        "sha256": hashlib.sha256(SECOND_ATTACHMENT).hexdigest(),
    })
    second.pop("original_name", None)
    manifest["attachments"].append(second)
    manifest["records"][0]["attachment_ids"].append(second["id"])
    members[second["member_path"]] = SECOND_ATTACHMENT
    return manifest, members


class PortableCompatibilityTests(unittest.TestCase):
    def test_every_d152_example_round_trips_with_a_full_layer_report(self) -> None:
        for name in PROFILE_EXAMPLES:
            with self.subTest(example=name):
                manifest, secret = example(name), passphrase()
                members = embedded_members(manifest)
                package = write_portable_package(manifest, members, secret)
                opened, opened_members, report = read_portable_package(package, secret)
                self.assertEqual(opened, manifest)
                self.assertEqual(opened_members, members)
                self.assertEqual(report, {
                    "container": "PASS", "schema": "PASS", "semantic": "PASS", "blob": "PASS",
                    "embedded_objects": len(members), "d152_review_baseline": 1, "security": "NOT_CLAIMED",
                })

    def test_self_contained_carries_its_attachment_and_references_only_carries_none(self) -> None:
        self.assertEqual(len(embedded_members(example("self-contained.json"))), 1)
        self.assertEqual(embedded_members(example("references-only.json")), {})

    def test_two_embedded_attachments_keep_their_manifest_order(self) -> None:
        manifest, members = two_attachment_manifest()
        secret = passphrase()
        _, opened_members, report = read_portable_package(write_portable_package(manifest, members, secret), secret)
        self.assertEqual(opened_members, members)
        self.assertEqual(report["embedded_objects"], 2)

    def test_writer_refuses_an_invalid_manifest_before_encryption(self) -> None:
        manifest = example("self-contained.json")
        manifest["records"][0]["ingestion"]["owner_confirmation"]["status"] = "proposed"
        with self.assertRaisesRegex(PortableDataError, "^manifest failed PDH core schema validation$"):
            write_portable_package(manifest, embedded_members(example("self-contained.json")), passphrase())

    def test_writer_reports_the_failed_semantic_layer_without_values(self) -> None:
        manifest = example("self-contained.json")
        manifest["records"][0]["attachment_ids"] = []
        with self.assertRaisesRegex(PortableDataError, "semantic: ingestion source attachment is not linked"):
            write_portable_package(manifest, embedded_members(example("self-contained.json")), passphrase())

    def test_writer_refuses_an_unknown_format_version(self) -> None:
        manifest = example("excerpt.json")
        manifest["format_version"] = "0.2.0"
        with self.assertRaisesRegex(PortableDataError, "schema validation"):
            write_portable_package(manifest, {}, passphrase())

    def test_writer_refuses_a_missing_or_extra_member(self) -> None:
        manifest = example("self-contained.json")
        with self.assertRaisesRegex(PortableDataError, "embedded member is missing"):
            write_portable_package(manifest, {}, passphrase())
        members = embedded_members(manifest)
        members["attachments/unlisted.txt"] = b"synthetic"
        with self.assertRaisesRegex(PortableDataError, "member has no embedded descriptor"):
            write_portable_package(manifest, members, passphrase())

    def test_writer_refuses_bytes_for_a_references_only_attachment(self) -> None:
        manifest = example("references-only.json")
        with self.assertRaisesRegex(PortableDataError, "member has no embedded descriptor"):
            write_portable_package(manifest, {"attachments/synthetic-image.png": b"synthetic"}, passphrase())

    def test_writer_refuses_a_changed_length_or_digest(self) -> None:
        manifest = example("self-contained.json")
        path, data = next(iter(embedded_members(manifest).items()))
        with self.assertRaisesRegex(PortableDataError, "byte length mismatch"):
            write_portable_package(manifest, {path: data + b"x"}, passphrase())
        changed = bytes([data[0] ^ 1]) + data[1:]
        with self.assertRaisesRegex(PortableDataError, "digest mismatch"):
            write_portable_package(manifest, {path: changed}, passphrase())

    def test_writer_refuses_swapped_members(self) -> None:
        manifest, members = two_attachment_manifest()
        first, second = list(members)
        with self.assertRaisesRegex(PortableDataError, "blob:"):
            write_portable_package(manifest, {first: members[second], second: members[first]}, passphrase())

    def test_reader_validates_the_manifest_after_authentication(self) -> None:
        manifest, secret = example("excerpt.json"), passphrase()
        manifest["records"][0]["state"] = "unknown-state"
        package = create_package(manifest, [], secret)
        with self.assertRaisesRegex(PortableDataError, "^manifest failed PDH core schema validation$"):
            read_portable_package(package, secret)

    def test_reader_rejects_swapped_or_missing_objects(self) -> None:
        manifest, members = two_attachment_manifest()
        secret = passphrase()
        swapped = create_package(manifest, list(reversed(list(members.values()))), secret)
        with self.assertRaisesRegex(PortableDataError, "blob: byte length mismatch|blob: digest mismatch"):
            read_portable_package(swapped, secret)
        missing = create_package(manifest, list(members.values())[:1], secret)
        with self.assertRaisesRegex(PortableDataError, "object count does not match"):
            read_portable_package(missing, secret)

    def test_reader_authenticates_before_any_d152_check(self) -> None:
        manifest = example("self-contained.json")
        package = write_portable_package(manifest, embedded_members(manifest), passphrase())
        with self.assertRaisesRegex(AuthenticationError, "authentication failed"):
            read_portable_package(package, passphrase())

    def test_errors_never_carry_manifest_values(self) -> None:
        manifest = example("self-contained.json")
        marker = "synthetic-marker-" + uuid.uuid4().hex
        manifest["records"][0]["state"] = marker
        with self.assertRaises(PortableDataError) as caught:
            write_portable_package(manifest, embedded_members(example("self-contained.json")), passphrase())
        self.assertNotIn(marker, str(caught.exception))
        self.assertIsNone(caught.exception.__cause__)

    def test_a_changed_d152_schema_or_baseline_number_stops_the_layer(self) -> None:
        manifest = example("excerpt.json")
        with tempfile.TemporaryDirectory() as temporary:
            changed_schema = Path(temporary) / "schema-changed"
            shutil.copytree(DRAFT_ROOT, changed_schema, ignore=shutil.ignore_patterns("__pycache__"))
            schema = changed_schema / "schema" / "pdh-package-0.1.schema.json"
            schema.write_bytes(schema.read_bytes() + b"\n")
            with self.assertRaisesRegex(PortableDataError, "changed since review baseline 1"):
                write_portable_package(manifest, {}, passphrase(), draft_root=changed_schema)

            next_baseline = Path(temporary) / "baseline-2"
            shutil.copytree(DRAFT_ROOT, next_baseline, ignore=shutil.ignore_patterns("__pycache__"))
            record = next_baseline / "REVIEW-BASELINE.json"
            document = json.loads(record.read_text(encoding="utf-8"))
            document["baseline"] = 2
            record.write_bytes(json.dumps(document).encode("utf-8"))
            with self.assertRaisesRegex(PortableDataError, "not the supported baseline 1"):
                write_portable_package(manifest, {}, passphrase(), draft_root=next_baseline)

    def test_public_portable_vector_is_stable_and_readable(self) -> None:
        committed = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))
        spec = importlib.util.spec_from_file_location("pdh_portable_vector_generator", VECTOR_GENERATOR)
        assert spec and spec.loader
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        self.assertEqual(generator.vector_document(), committed)
        package = base64.b64decode(committed["package_base64"])
        self.assertEqual(hashlib.sha256(package).hexdigest(), committed["package_sha256"])
        manifest, members, report = read_portable_package(package, committed["public_test_passphrase"])
        self.assertEqual(manifest, committed["expected_manifest"])
        self.assertEqual({path: base64.b64encode(data).decode("ascii") for path, data in members.items()},
                         committed["expected_members_base64"])
        self.assertEqual(report["security"], "NOT_CLAIMED")

    def test_vector_identifiers_differ_from_vector_001(self) -> None:
        def header(path: Path) -> dict[str, object]:
            package = base64.b64decode(json.loads(path.read_text(encoding="utf-8"))["package_base64"])
            size = int.from_bytes(package[9:13], "big")
            return json.loads(package[13:13 + size])

        first = header(ROOT / "test-vectors" / "pdh-secure-1-passphrase-001.json")
        second = header(VECTOR_PATH)
        self.assertNotEqual(first["package_id"], second["package_id"])
        self.assertNotEqual(first["envelopes"][0]["envelope_id"], second["envelopes"][0]["envelope_id"])


if __name__ == "__main__":
    unittest.main()
