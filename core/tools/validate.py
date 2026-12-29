import argparse
from collections import deque
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schema" / "pdh-package-0.1.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())

CORE_RELATION_TYPES = {
    "urn:pdh:relation:classified-as": "urn:pdh:record-type:concept",
    "urn:pdh:relation:supports-project": "urn:pdh:record-type:project",
    "urn:pdh:relation:belongs-to-area": "urn:pdh:record-type:area",
    "urn:pdh:relation:resource-for": "urn:pdh:record-type:resource-collection",
    "http://www.w3.org/2004/02/skos/core#broader": "urn:pdh:record-type:concept",
    "http://www.w3.org/2004/02/skos/core#related": "urn:pdh:record-type:concept",
}

CONCEPT_RELATIONS = {
    "http://www.w3.org/2004/02/skos/core#broader",
    "http://www.w3.org/2004/02/skos/core#related",
}

ACYCLIC_RELATIONS = {
    "http://www.w3.org/2004/02/skos/core#broader",
    "urn:pdh:relation:part-of",
    "urn:pdh:relation:depends-on",
    "urn:pdh:relation:supersedes",
}


class ConformanceError(ValueError):
    pass


def _reject_duplicates(values, label):
    if len(values) != len(set(values)):
        raise ConformanceError(f"semantic: duplicate {label}")


def _parse_timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _assert_acyclic(edges, predicate):
    graph = {}
    nodes = set()
    indegree = {}
    for source, target in edges:
        graph.setdefault(source, set()).add(target)
        nodes.update((source, target))
        indegree.setdefault(source, 0)
        indegree[target] = indegree.get(target, 0) + 1
    ready = deque(node for node in nodes if indegree[node] == 0)
    visited_count = 0
    while ready:
        node = ready.popleft()
        visited_count += 1
        for target in graph.get(node, ()):
            indegree[target] -= 1
            if indegree[target] == 0:
                ready.append(target)
    if visited_count != len(nodes):
        raise ConformanceError(f"semantic: cycle in {predicate}")


def _has_path(graph, source, target):
    pending = [source]
    seen = set()
    while pending:
        node = pending.pop()
        if node == target:
            return True
        if node in seen:
            continue
        seen.add(node)
        pending.extend(graph.get(node, ()))
    return False


def validate_record_transition(previous, current):
    if previous["id"] != current["id"]:
        raise ConformanceError("transition: record id changed")
    if previous["type"] != current["type"]:
        raise ConformanceError("transition: record type changed")
    if previous["created_at"] != current["created_at"]:
        raise ConformanceError("transition: created_at changed")
    if current["revision"] != previous["revision"] + 1:
        raise ConformanceError("transition: revision is not the immediate successor")
    if current.get("parent_revision_id") != previous["revision_id"]:
        raise ConformanceError("transition: parent revision does not match")
    if _parse_timestamp(current["modified_at"]) < _parse_timestamp(previous["modified_at"]):
        raise ConformanceError("transition: modified_at moved backwards")
    if previous["state"] == "deleted" and current["state"] != "deleted":
        raise ConformanceError("transition: deleted record was revived")
    if current["change_kind"] == "archive" and current["state"] != "archived":
        raise ConformanceError("transition: archive change is not archived")
    if current["change_kind"] == "unarchive" and current["state"] != "active":
        raise ConformanceError("transition: unarchive change is not active")
    if current["change_kind"] == "delete" and current["state"] != "deleted":
        raise ConformanceError("transition: delete change is not deleted")
    if current["change_kind"] == "restore" and current["state"] == "deleted":
        raise ConformanceError("transition: restore cannot create a tombstone")
    if previous["state"] != current["state"]:
        expected = {
            ("active", "archived"): {"archive", "restore"},
            ("archived", "active"): {"unarchive", "restore"},
            ("active", "deleted"): {"delete"},
            ("archived", "deleted"): {"delete"},
        }.get((previous["state"], current["state"]), set())
        if current["change_kind"] not in expected:
            raise ConformanceError("transition: state change kind is invalid")
    return {"transition": "PASS"}


def validate_retention_window(current, retained_revisions, minimum_prior=2):
    if minimum_prior < 1:
        raise ValueError("minimum_prior must be positive")
    matching = [item for item in retained_revisions if item["id"] == current["id"]]
    by_revision = {item["revision"]: item for item in matching}
    if len(by_revision) != len(matching):
        raise ConformanceError("history: duplicate record revision")
    required_count = min(minimum_prior, current["revision"] - 1)
    required_numbers = range(current["revision"] - required_count, current["revision"])
    missing = [number for number in required_numbers if number not in by_revision]
    if missing:
        raise ConformanceError("history: required fallback revision is missing")
    child = current
    for number in reversed(list(required_numbers)):
        parent = by_revision[number]
        validate_record_transition(parent, child)
        child = parent
    return {"history": "PASS", "prior_revisions_checked": required_count}


def validate_expected_revision(current, expected_revision):
    if current["revision"] != expected_revision:
        raise ConformanceError(
            f"conflict: revision conflict; expected {expected_revision}, current {current['revision']}"
        )
    return {"concurrency": "PASS", "revision": current["revision"]}


def validate_manifest(document):
    errors = sorted(VALIDATOR.iter_errors(document), key=lambda error: list(error.path))
    if errors:
        location = ".".join(str(part) for part in errors[0].path) or "$"
        raise ConformanceError(f"schema: {location}: {errors[0].message}")

    current_records = document["records"]
    historical_records = document["record_revisions"]
    all_snapshots = current_records + historical_records
    record_ids = [record["id"] for record in current_records]
    attachment_ids = [attachment["id"] for attachment in document["attachments"]]
    _reject_duplicates(record_ids, "record id")
    _reject_duplicates(attachment_ids, "attachment id")
    _reject_duplicates(record_ids + attachment_ids, "object id")
    _reject_duplicates([record["revision_id"] for record in all_snapshots], "revision id")
    _reject_duplicates(
        [(record["id"], record["revision"]) for record in all_snapshots],
        "record revision",
    )

    available_records = set(record_ids)
    records_by_id = {record["id"]: record for record in current_records}
    revisions_by_id = {record["revision_id"]: record for record in all_snapshots}
    available_attachments = set(attachment_ids)
    if set(record["id"] for record in historical_records) - available_records:
        raise ConformanceError("history: revision has no current record")
    missing_roots = set(document["selection"]["root_record_ids"]) - available_records
    if missing_roots:
        raise ConformanceError("semantic: root record is not present")
    for attachment in document["attachments"]:
        locator = attachment.get("locator")
        if locator is not None and "@" in urlsplit(locator).netloc:
            raise ConformanceError("semantic: external locator carries credentials")

    relation_edges = {predicate: [] for predicate in ACYCLIC_RELATIONS}
    related_pairs = set()
    current_revision_ids = {record["revision_id"] for record in current_records}
    for record in all_snapshots:
        if _parse_timestamp(record["modified_at"]) < _parse_timestamp(record["created_at"]):
            raise ConformanceError("semantic: modified_at precedes created_at")
        if record["state"] == "archived":
            archived_at = _parse_timestamp(record["archived_at"])
            if archived_at < _parse_timestamp(record["created_at"]):
                raise ConformanceError("semantic: archived_at precedes created_at")
            if archived_at > _parse_timestamp(record["modified_at"]):
                raise ConformanceError("semantic: archived_at follows modified_at")
        if set(record["attachment_ids"]) - available_attachments:
            raise ConformanceError("semantic: attachment reference is not present")
        ingestion = record.get("ingestion")
        if ingestion is not None:
            source_attachment_ids = set(ingestion["source_attachment_ids"])
            if source_attachment_ids - available_attachments:
                raise ConformanceError("semantic: ingestion source attachment is not present")
            if source_attachment_ids - set(record["attachment_ids"]):
                raise ConformanceError("semantic: ingestion source attachment is not linked by the record")
        if record["change_kind"] == "archive" and record["state"] != "archived":
            raise ConformanceError("semantic: archive change is not archived")
        if record["change_kind"] == "unarchive" and record["state"] != "active":
            raise ConformanceError("semantic: unarchive change is not active")
        if record["change_kind"] == "delete" and record["state"] != "deleted":
            raise ConformanceError("semantic: delete change is not deleted")
        if record["change_kind"] == "restore" and record["state"] == "deleted":
            raise ConformanceError("semantic: restore cannot create a tombstone")
        relation_keys = []
        for relation in record["relations"]:
            target = relation.get("record_id")
            if target is not None and target not in available_records:
                raise ConformanceError("semantic: internal relation target is not present")
            target_key = ("record", target) if target is not None else ("external", relation["external_uri"])
            relation_keys.append((relation["predicate"], *target_key))
            if target is None:
                continue
            predicate = relation["predicate"]
            if predicate in ACYCLIC_RELATIONS:
                if target == record["id"]:
                    raise ConformanceError(f"semantic: self relation in {predicate}")
                if record["revision_id"] in current_revision_ids:
                    relation_edges[predicate].append((record["id"], target))
            expected_type = CORE_RELATION_TYPES.get(predicate)
            if expected_type is not None and records_by_id[target]["type"] != expected_type:
                raise ConformanceError(f"semantic: invalid target type for {predicate}")
            if predicate in CONCEPT_RELATIONS and record["type"] != "urn:pdh:record-type:concept":
                raise ConformanceError(f"semantic: invalid source type for {predicate}")
            pair = frozenset((record["id"], target))
            if (
                predicate == "http://www.w3.org/2004/02/skos/core#related"
                and record["revision_id"] in current_revision_ids
            ):
                related_pairs.add(pair)
        _reject_duplicates(relation_keys, "relation")

    history_by_record = {record_id: [] for record_id in record_ids}
    for revision in historical_records:
        current = records_by_id[revision["id"]]
        if revision["revision"] >= current["revision"]:
            raise ConformanceError("history: prior revision is not older than current")
        if revision["type"] != current["type"]:
            raise ConformanceError("history: record type changed")
        if revision["created_at"] != current["created_at"]:
            raise ConformanceError("history: created_at changed")
        history_by_record[revision["id"]].append(revision)

    for snapshot in all_snapshots:
        parent_id = snapshot.get("parent_revision_id")
        if parent_id in revisions_by_id:
            validate_record_transition(revisions_by_id[parent_id], snapshot)
        restored_id = snapshot.get("restored_from_revision_id")
        restored_number = snapshot.get("restored_from_revision")
        if restored_number is not None and restored_number >= snapshot["revision"]:
            raise ConformanceError("history: restore source is not older")
        if restored_id in revisions_by_id:
            restored = revisions_by_id[restored_id]
            if restored["id"] != snapshot["id"]:
                raise ConformanceError("history: restore source belongs to another record")
            if restored["revision"] >= snapshot["revision"]:
                raise ConformanceError("history: restore source is not older")
            if restored["revision"] != restored_number:
                raise ConformanceError("history: restore source number does not match")

    history = document["history"]
    if history["mode"] == "include-history" and history["closure"] == "complete":
        if history.get("omitted_revision_count", 0) != 0:
            raise ConformanceError("history: complete history cannot declare omissions")
        for current in current_records:
            if history["depth"] == "all":
                depth = current["revision"] - 1
            else:
                depth = history["depth"]
            if depth > 0:
                validate_retention_window(current, history_by_record[current["id"]], depth)
            restored_id = current.get("restored_from_revision_id")
            restored_number = current.get("restored_from_revision")
            if restored_id is not None:
                must_be_included = history["depth"] == "all" or (
                    isinstance(history["depth"], int)
                    and restored_number >= current["revision"] - history["depth"]
                )
                if must_be_included and restored_id not in revisions_by_id:
                    raise ConformanceError("history: required restore source is missing")

    for predicate, edges in relation_edges.items():
        _assert_acyclic(edges, predicate)
    broader_graph = {}
    for source, target in relation_edges["http://www.w3.org/2004/02/skos/core#broader"]:
        broader_graph.setdefault(source, set()).add(target)
    for pair in related_pairs:
        if len(pair) != 2:
            continue
        first, second = tuple(pair)
        if _has_path(broader_graph, first, second) or _has_path(broader_graph, second, first):
            raise ConformanceError("semantic: concepts cannot be both broader and related")

    if document["selection"]["scope"] == "all" and document["selection"]["closure"] != "complete":
        raise ConformanceError("semantic: all scope requires complete closure")

    return {"schema": "PASS", "semantic": "PASS"}


def validate_embedded_members(document, member_root):
    validate_manifest(document)
    member_root = Path(member_root).resolve()
    checked = 0
    for attachment in document["attachments"]:
        if attachment["disposition"] != "embedded":
            continue
        relative = PurePosixPath(attachment["member_path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ConformanceError("blob: unsafe member path")
        candidate = member_root.joinpath(*relative.parts).resolve()
        try:
            candidate.relative_to(member_root)
        except ValueError as exc:
            raise ConformanceError("blob: member escapes package root") from exc
        if not candidate.is_file():
            raise ConformanceError("blob: embedded member is missing")
        if candidate.stat().st_size != attachment["byte_length"]:
            raise ConformanceError("blob: byte length mismatch")
        if _sha256_file(candidate) != attachment["sha256"]:
            raise ConformanceError("blob: digest mismatch")
        checked += 1
    return {"schema": "PASS", "semantic": "PASS", "blob": "PASS", "embedded_checked": checked}


def load_and_validate(path, member_root=None):
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if member_root is None:
        return validate_manifest(document)
    return validate_embedded_members(document, member_root)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate a synthetic PDH draft manifest.")
    parser.add_argument("manifest", type=Path)
    parser.add_argument(
        "--member-root",
        type=Path,
        help="Directory containing embedded member paths. External locators are never fetched.",
    )
    arguments = parser.parse_args(argv)
    try:
        result = load_and_validate(arguments.manifest, arguments.member_root)
    except (ConformanceError, json.JSONDecodeError, OSError) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, ensure_ascii=True))
        return 1
    print(json.dumps({"status": "PASS", **result}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
