import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate import (
    ConformanceError,
    SCHEMA,
    load_and_validate,
    validate_embedded_members,
    validate_expected_revision,
    validate_manifest,
    validate_record_transition,
    validate_retention_window,
)


def read_example(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


class PackageConformanceTests(unittest.TestCase):
    def setUp(self):
        self.self_contained = read_example("self-contained.json")
        self.excerpt = read_example("excerpt.json")
        self.references_only = read_example("references-only.json")
        self.taxonomy = read_example("taxonomy-and-relations.json")
        self.revision_history = read_example("revision-history.json")

    def test_all_synthetic_profiles_are_valid(self):
        for document in (
            self.self_contained,
            self.excerpt,
            self.references_only,
            self.taxonomy,
            self.revision_history,
        ):
            self.assertEqual(validate_manifest(document), {"schema": "PASS", "semantic": "PASS"})

    def test_confirmed_file_extraction_carries_source_and_owner_decision(self):
        record = self.self_contained["records"][0]
        self.assertEqual(record["ingestion"]["extraction_scope"], "metadata-only")
        self.assertEqual(record["ingestion"]["owner_confirmation"]["status"], "confirmed")
        self.assertEqual(validate_manifest(self.self_contained)["semantic"], "PASS")

    def test_ingestion_rejects_unconfirmed_or_unlinked_source_file(self):
        unconfirmed = copy.deepcopy(self.self_contained)
        unconfirmed["records"][0]["ingestion"]["owner_confirmation"]["status"] = "proposed"
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(unconfirmed)

        unlinked = copy.deepcopy(self.self_contained)
        unlinked["records"][0]["attachment_ids"] = []
        with self.assertRaisesRegex(ConformanceError, "ingestion source attachment is not linked"):
            validate_manifest(unlinked)

    def test_caption_can_change_without_changing_identity_or_semantic_type(self):
        document = copy.deepcopy(self.taxonomy)
        previous = copy.deepcopy(document["records"][0])
        current = document["records"][0]
        current["title"] = "A different user-selected caption"
        current["revision_id"] = "23e3621e-b879-475b-a1d6-124bdef6f49b"
        current["revision"] = 2
        current["parent_revision_id"] = previous["revision_id"]
        current["change_kind"] = "update"
        current["modified_at"] = "2026-11-13T07:45:00Z"
        self.assertEqual(validate_manifest(document)["semantic"], "PASS")
        self.assertEqual(validate_record_transition(previous, current), {"transition": "PASS"})

    def test_record_transition_rejects_semantic_type_change(self):
        previous = copy.deepcopy(self.taxonomy["records"][0])
        current = copy.deepcopy(previous)
        current["revision"] = 2
        current["type"] = "urn:pdh:record-type:knowledge-note"
        with self.assertRaisesRegex(ConformanceError, "record type changed"):
            validate_record_transition(previous, current)

    def test_record_transition_rejects_non_increasing_revision(self):
        previous = copy.deepcopy(self.taxonomy["records"][0])
        current = copy.deepcopy(previous)
        current["title"] = "Changed without a revision"
        with self.assertRaisesRegex(ConformanceError, "not the immediate successor"):
            validate_record_transition(previous, current)

    def test_expected_revision_rejects_silent_stale_overwrite(self):
        current = self.revision_history["records"][0]
        with self.assertRaisesRegex(ConformanceError, "revision conflict"):
            validate_expected_revision(current, 3)
        self.assertEqual(
            validate_expected_revision(current, 4),
            {"concurrency": "PASS", "revision": 4},
        )

    def test_complete_two_revision_fallback_window_is_valid(self):
        current = self.revision_history["records"][0]
        retained = self.revision_history["record_revisions"]
        self.assertEqual(
            validate_retention_window(current, retained),
            {"history": "PASS", "prior_revisions_checked": 2},
        )

    def test_fallback_window_rejects_missing_immediate_revision(self):
        document = copy.deepcopy(self.revision_history)
        document["record_revisions"].pop(0)
        with self.assertRaisesRegex(ConformanceError, "required fallback revision is missing"):
            validate_manifest(document)

    def test_complete_all_history_rejects_missing_first_revision(self):
        document = copy.deepcopy(self.revision_history)
        document["history"]["depth"] = "all"
        with self.assertRaisesRegex(ConformanceError, "required fallback revision is missing"):
            validate_manifest(document)

    def test_complete_all_history_accepts_full_chain(self):
        document = copy.deepcopy(self.revision_history)
        first = copy.deepcopy(document["record_revisions"][-1])
        first["revision_id"] = "a2d6f27e-6b9d-4e70-8e2c-fd54d9b46901"
        first["revision"] = 1
        first.pop("parent_revision_id")
        first["change_kind"] = "create"
        first["title"] = "Synthetic initial meeting"
        first["modified_at"] = "2026-11-13T10:00:00Z"
        document["record_revisions"].append(first)
        document["history"]["depth"] = "all"
        self.assertEqual(validate_manifest(document)["semantic"], "PASS")

    def test_history_rejects_changed_type(self):
        document = copy.deepcopy(self.revision_history)
        document["record_revisions"][-1]["type"] = "urn:pdh:record-type:task"
        with self.assertRaisesRegex(ConformanceError, "record type changed"):
            validate_manifest(document)

    def test_history_rejects_broken_parent_pointer(self):
        document = copy.deepcopy(self.revision_history)
        document["records"][0]["parent_revision_id"] = "588529ac-99d8-4de0-9585-9be9986b500c"
        with self.assertRaisesRegex(ConformanceError, "parent revision does not match"):
            validate_manifest(document)

    def test_history_rejects_duplicate_revision_id(self):
        document = copy.deepcopy(self.revision_history)
        document["record_revisions"][-1]["revision_id"] = document["record_revisions"][0]["revision_id"]
        with self.assertRaisesRegex(ConformanceError, "duplicate revision id"):
            validate_manifest(document)

    def test_revisions_share_one_unchanged_attachment_descriptor(self):
        document = copy.deepcopy(self.self_contained)
        previous = copy.deepcopy(document["records"][0])
        current = document["records"][0]
        current["revision_id"] = "7076e98a-47d4-4389-8cd6-df26b0864f0b"
        current["revision"] = 2
        current["parent_revision_id"] = previous["revision_id"]
        current["change_kind"] = "update"
        current["modified_at"] = "2026-11-12T09:45:00Z"
        current["title"] = "Synthetic revised workshop note"
        document["history"] = {"mode": "include-history", "depth": 1, "closure": "complete"}
        document["record_revisions"] = [previous]
        self.assertEqual(validate_embedded_members(document, ROOT / "examples")["blob"], "PASS")
        self.assertEqual(len(document["attachments"]), 1)

    def test_partial_history_may_declare_an_omitted_revision(self):
        document = copy.deepcopy(self.revision_history)
        document["history"]["closure"] = "partial"
        document["history"]["omitted_revision_count"] = 1
        document["record_revisions"].pop()
        self.assertEqual(validate_manifest(document)["semantic"], "PASS")

    def test_current_only_rejects_carried_revision_history(self):
        document = copy.deepcopy(self.excerpt)
        document["record_revisions"] = [copy.deepcopy(document["records"][0])]
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(document)

    def test_restore_revision_is_newer_than_source_and_parented_to_latest(self):
        current = self.revision_history["records"][0]
        latest_prior, restored_source = self.revision_history["record_revisions"]
        self.assertEqual(current["parent_revision_id"], latest_prior["revision_id"])
        self.assertEqual(current["restored_from_revision_id"], restored_source["revision_id"])
        self.assertGreater(current["revision"], restored_source["revision"])
        self.assertEqual(validate_record_transition(latest_prior, current), {"transition": "PASS"})

    def test_restore_requires_source_revision_number(self):
        document = copy.deepcopy(self.revision_history)
        document["records"][0].pop("restored_from_revision")
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(document)

    def test_restore_source_id_and_number_must_match(self):
        document = copy.deepcopy(self.revision_history)
        document["records"][0]["restored_from_revision"] = 3
        with self.assertRaisesRegex(ConformanceError, "source number does not match"):
            validate_manifest(document)

    def test_self_contained_blob_is_present_and_matches_digest(self):
        result = validate_embedded_members(self.self_contained, ROOT / "examples")
        self.assertEqual(result["blob"], "PASS")
        self.assertEqual(result["embedded_checked"], 1)

    def test_schema_has_no_universal_record_or_attachment_ceiling(self):
        self.assertNotIn("maxItems", SCHEMA["properties"]["records"])
        self.assertNotIn("maxItems", SCHEMA["properties"]["attachments"])

    def test_unknown_version_is_rejected(self):
        document = copy.deepcopy(self.excerpt)
        document["format_version"] = "999.0.0"
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(document)

    def test_duplicate_identifier_across_record_and_attachment_is_rejected(self):
        document = copy.deepcopy(self.self_contained)
        document["attachments"][0]["id"] = document["records"][0]["id"]
        document["records"][0]["attachment_ids"] = [document["records"][0]["id"]]
        with self.assertRaisesRegex(ConformanceError, "duplicate object id"):
            validate_manifest(document)

    def test_missing_root_record_is_rejected(self):
        document = copy.deepcopy(self.excerpt)
        document["selection"]["root_record_ids"] = ["1a320298-0df7-4c27-bef8-767ac5bbb3c0"]
        with self.assertRaisesRegex(ConformanceError, "root record"):
            validate_manifest(document)

    def test_missing_attachment_reference_is_rejected(self):
        document = copy.deepcopy(self.excerpt)
        document["records"][0]["attachment_ids"] = ["5445b9b1-6d21-4a15-b892-65a771fcefff"]
        with self.assertRaisesRegex(ConformanceError, "attachment reference"):
            validate_manifest(document)

    def test_missing_internal_relation_target_is_rejected(self):
        document = copy.deepcopy(self.excerpt)
        document["records"][0]["relations"] = [{
            "predicate": "urn:pdh:relation:depends-on",
            "record_id": "036ca45f-56ac-4141-a449-b069a5dedde4"
        }]
        with self.assertRaisesRegex(ConformanceError, "internal relation"):
            validate_manifest(document)

    def test_external_relation_does_not_require_network_or_local_target(self):
        self.assertEqual(validate_manifest(self.excerpt)["semantic"], "PASS")

    def test_modified_before_created_is_rejected(self):
        document = copy.deepcopy(self.excerpt)
        document["records"][0]["modified_at"] = "2026-11-01T00:00:00Z"
        with self.assertRaisesRegex(ConformanceError, "modified_at"):
            validate_manifest(document)

    def test_timestamp_offsets_are_compared_as_instants(self):
        document = copy.deepcopy(self.excerpt)
        document["records"][0]["created_at"] = "2026-11-12T10:00:00+05:00"
        document["records"][0]["modified_at"] = "2026-11-12T06:00:00Z"
        self.assertEqual(validate_manifest(document)["semantic"], "PASS")

    def test_timestamp_offset_cannot_hide_an_earlier_modification(self):
        document = copy.deepcopy(self.excerpt)
        document["records"][0]["created_at"] = "2026-11-12T10:00:00Z"
        document["records"][0]["modified_at"] = "2026-11-12T11:00:00+02:00"
        with self.assertRaisesRegex(ConformanceError, "modified_at"):
            validate_manifest(document)

    def test_all_scope_with_partial_closure_is_rejected(self):
        document = copy.deepcopy(self.excerpt)
        document["selection"]["scope"] = "all"
        with self.assertRaisesRegex(ConformanceError, "complete closure"):
            validate_manifest(document)

    def test_self_contained_profile_rejects_external_attachment(self):
        document = copy.deepcopy(self.self_contained)
        attachment = document["attachments"][0]
        attachment["disposition"] = "external"
        attachment["locator"] = "https://example.invalid/object"
        del attachment["member_path"]
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(document)

    def test_references_only_profile_rejects_embedded_attachment(self):
        document = copy.deepcopy(self.references_only)
        attachment = document["attachments"][0]
        attachment["disposition"] = "embedded"
        attachment["member_path"] = "attachments/object.png"
        del attachment["locator"]
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(document)

    def test_active_record_requires_content(self):
        document = copy.deepcopy(self.excerpt)
        document["records"][0]["content"] = []
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(document)

    def test_deleted_record_is_a_content_free_tombstone(self):
        document = copy.deepcopy(self.excerpt)
        record = document["records"][0]
        record["state"] = "deleted"
        record["revision"] = 2
        record["revision_id"] = "61bbd7de-ea67-4453-961c-c9497b04b519"
        record["parent_revision_id"] = self.excerpt["records"][0]["revision_id"]
        record["change_kind"] = "delete"
        record["content"] = []
        record["attachment_ids"] = []
        del record["title"]
        self.assertEqual(validate_manifest(document)["semantic"], "PASS")

    def test_deleted_record_rejects_title_or_content(self):
        document = copy.deepcopy(self.excerpt)
        document["records"][0]["state"] = "deleted"
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(document)

    def test_archived_record_keeps_content_and_semantic_type(self):
        document = copy.deepcopy(self.taxonomy)
        record = document["records"][0]
        semantic_type = record["type"]
        record["state"] = "archived"
        record["archived_at"] = "2026-11-13T07:30:00Z"
        self.assertEqual(validate_manifest(document)["semantic"], "PASS")
        self.assertEqual(record["type"], semantic_type)

    def test_archived_record_requires_archived_at(self):
        document = copy.deepcopy(self.taxonomy)
        document["records"][0]["state"] = "archived"
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(document)

    def test_active_record_rejects_archived_at(self):
        document = copy.deepcopy(self.taxonomy)
        document["records"][0]["archived_at"] = "2026-11-13T07:30:00Z"
        with self.assertRaisesRegex(ConformanceError, "schema"):
            validate_manifest(document)

    def test_archived_at_must_fit_record_timeline(self):
        document = copy.deepcopy(self.taxonomy)
        record = document["records"][0]
        record["state"] = "archived"
        record["archived_at"] = "2026-11-13T07:45:00Z"
        with self.assertRaisesRegex(ConformanceError, "archived_at follows modified_at"):
            validate_manifest(document)

    def test_para_relation_requires_correct_internal_target_type(self):
        document = copy.deepcopy(self.taxonomy)
        document["records"][0]["relations"][1]["record_id"] = document["records"][1]["id"]
        with self.assertRaisesRegex(ConformanceError, "invalid target type"):
            validate_manifest(document)

    def test_duplicate_relation_is_rejected(self):
        document = copy.deepcopy(self.taxonomy)
        document["records"][0]["relations"].append(copy.deepcopy(document["records"][0]["relations"][0]))
        with self.assertRaisesRegex(ConformanceError, "duplicate relation"):
            validate_manifest(document)

    def test_hierarchical_self_relation_is_rejected(self):
        document = copy.deepcopy(self.taxonomy)
        concept = document["records"][1]
        concept["relations"] = [{
            "predicate": "http://www.w3.org/2004/02/skos/core#broader",
            "record_id": concept["id"],
        }]
        with self.assertRaisesRegex(ConformanceError, "self relation"):
            validate_manifest(document)

    def test_skos_relation_requires_concept_source_and_target(self):
        document = copy.deepcopy(self.taxonomy)
        procedure = document["records"][0]
        concept = document["records"][1]
        procedure["relations"] = [{
            "predicate": "http://www.w3.org/2004/02/skos/core#broader",
            "record_id": concept["id"],
        }]
        with self.assertRaisesRegex(ConformanceError, "invalid source type"):
            validate_manifest(document)

    def test_hierarchical_cycle_is_rejected(self):
        document = copy.deepcopy(self.taxonomy)
        first = document["records"][1]
        second = copy.deepcopy(first)
        second["id"] = "4f1d7200-19b6-48f5-8654-959b4ae223c4"
        second["revision_id"] = "05f04ac6-c9eb-42aa-886b-b0a2aa655e5a"
        second["title"] = "Second synthetic concept"
        first["relations"] = [{
            "predicate": "http://www.w3.org/2004/02/skos/core#broader",
            "record_id": second["id"],
        }]
        second["relations"] = [{
            "predicate": "http://www.w3.org/2004/02/skos/core#broader",
            "record_id": first["id"],
        }]
        document["records"].append(second)
        with self.assertRaisesRegex(ConformanceError, "cycle"):
            validate_manifest(document)

    def test_concepts_cannot_be_both_broader_and_related(self):
        document = copy.deepcopy(self.taxonomy)
        first = document["records"][1]
        second = copy.deepcopy(first)
        second["id"] = "4f1d7200-19b6-48f5-8654-959b4ae223c4"
        second["revision_id"] = "05f04ac6-c9eb-42aa-886b-b0a2aa655e5a"
        second["title"] = "Second synthetic concept"
        first["relations"] = [
            {
                "predicate": "http://www.w3.org/2004/02/skos/core#broader",
                "record_id": second["id"],
            },
            {
                "predicate": "http://www.w3.org/2004/02/skos/core#related",
                "record_id": second["id"],
            },
        ]
        document["records"].append(second)
        with self.assertRaisesRegex(ConformanceError, "both broader and related"):
            validate_manifest(document)

    def test_transitive_broader_path_cannot_also_be_related(self):
        document = copy.deepcopy(self.taxonomy)
        first = document["records"][1]
        second = copy.deepcopy(first)
        second["id"] = "4f1d7200-19b6-48f5-8654-959b4ae223c4"
        second["revision_id"] = "05f04ac6-c9eb-42aa-886b-b0a2aa655e5a"
        second["title"] = "Second synthetic concept"
        third = copy.deepcopy(first)
        third["id"] = "a6a59e93-70b2-4adc-87e9-f50370fd7634"
        third["revision_id"] = "9f49c82c-dca1-4896-933b-a68fe5bd4f10"
        third["title"] = "Third synthetic concept"
        first["relations"] = [
            {
                "predicate": "http://www.w3.org/2004/02/skos/core#broader",
                "record_id": second["id"],
            },
            {
                "predicate": "http://www.w3.org/2004/02/skos/core#related",
                "record_id": third["id"],
            },
        ]
        second["relations"] = [{
            "predicate": "http://www.w3.org/2004/02/skos/core#broader",
            "record_id": third["id"],
        }]
        third["relations"] = []
        document["records"].extend((second, third))
        with self.assertRaisesRegex(ConformanceError, "both broader and related"):
            validate_manifest(document)

    def test_tampered_embedded_blob_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "attachments" / "synthetic-note.txt"
            target.parent.mkdir(parents=True)
            target.write_bytes(b"tampered")
            with self.assertRaisesRegex(ConformanceError, "byte length mismatch|digest mismatch"):
                validate_embedded_members(self.self_contained, root)

    def test_missing_embedded_blob_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ConformanceError, "embedded member is missing"):
                validate_embedded_members(self.self_contained, temporary)

    def test_member_path_traversal_is_rejected(self):
        document = copy.deepcopy(self.self_contained)
        document["attachments"][0]["member_path"] = "attachments/../synthetic-note.txt"
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ConformanceError, "schema|unsafe member path"):
                validate_embedded_members(document, temporary)

    def test_validator_never_fetches_external_locator(self):
        self.assertEqual(validate_manifest(self.references_only)["semantic"], "PASS")

    def test_external_locator_rejects_credentials(self):
        for locator in (
            "https://synthetic-user:synthetic-secret@example.invalid/synthetic-image.png",
            "https://synthetic-user@example.invalid/synthetic-image.png",
        ):
            document = copy.deepcopy(self.references_only)
            document["attachments"][0]["locator"] = locator
            with self.assertRaisesRegex(ConformanceError, "external locator carries credentials"):
                validate_manifest(document)

    def test_file_loader_validates_without_writing_plaintext(self):
        result = load_and_validate(ROOT / "examples" / "excerpt.json")
        self.assertEqual(result, {"schema": "PASS", "semantic": "PASS"})

    def test_command_line_validator_reports_pass(self):
        completed = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "validate.py"), str(ROOT / "examples" / "excerpt.json")],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["status"], "PASS")

    def test_command_line_validator_reports_fail(self):
        with tempfile.TemporaryDirectory() as temporary:
            invalid = Path(temporary) / "invalid.json"
            document = copy.deepcopy(self.excerpt)
            document["format_version"] = "unsupported"
            invalid.write_text(json.dumps(document), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "validate.py"), str(invalid)],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(completed.returncode, 1)
        result = json.loads(completed.stdout)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("schema", result["error"])


if __name__ == "__main__":
    unittest.main()
