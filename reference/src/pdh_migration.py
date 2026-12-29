"""Format-independent legacy migration pipeline (reference implementation), synthetic data only.

This module implements the safe migration sequence of
`core/MIGRATION-PDH1.md` section 2 around two pluggable parts: a
legacy decoder and a section mapper. It contains no PDH1 decoder. The PDH1 byte
definition is not in this repository, so this module makes no PDH1
compatibility claim: every report states `importable` and `lossless` as
`NOT_CLAIMED`.

Sequence:
1. Reject oversized input before anything else.
2. Detect the legacy marker without trying any password.
3. Use the password given for this one operation; authenticate and decrypt in
   memory. Authentication failure produces no plaintext and no fallback parse.
4. Parse the plaintext JSON under size, nesting, node, and duplicate-key limits.
5. Map known sections to PDH core record types; preserve unknown valid sections
   under a URI-named legacy extension unless they hold secret-like fields.
6. Every migrated record starts at revision 1 with `change_kind: create`; no
   earlier history is fabricated.
7. Produce a report of mapped, preserved, omitted, and rejected values and
   require an owner confirmation bound to this exact proposal before writing.
8. Write nothing to disk; the confirmed result is an in-memory package.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Protocol

from pdh_portable import SUPPORTED_BASELINE, _validate, write_portable_package
from pdh_reference import AuthenticationError, FormatError, _canonical_json

LEGACY_EXTENSION = "urn:pdh:extension:legacy-import:1"
FORMAT_NAME = "PDH Portable Data"
FORMAT_VERSION = "0.1.0-draft.3"
SECRET_KEY = re.compile(r"pass(word|phrase)|secret|token|credential|private[_-]?key|api[_-]?key|recovery", re.I)
FORBIDDEN_RECORD_FIELDS = ("id", "revision_id", "revision", "parent_revision_id", "change_kind",
                           "restored_from_revision_id", "restored_from_revision")


class MigrationError(FormatError):
    """A migration step failed; the message names the step and never carries plaintext or secrets."""


@dataclass(frozen=True)
class MigrationLimits:
    max_input_bytes: int = 64 * 1024 * 1024
    max_plaintext_bytes: int = 256 * 1024 * 1024
    max_depth: int = 64
    max_nodes: int = 1_000_000


class LegacyDecoder(Protocol):
    name: str

    def detect(self, data: bytes) -> bool:
        """Return True only when the marker matches. Must not use any password."""

    def decrypt(self, data: bytes, password: str, limits: MigrationLimits) -> bytes:
        """Authenticate, decrypt, and decompress in memory within the limits.

        Raise AuthenticationError on authentication failure and never return
        partially authenticated plaintext.
        """


@dataclass
class MappedSection:
    records: list[dict[str, object]] = field(default_factory=list)
    omitted: int = 0
    rejected: int = 0


class SectionMapper(Protocol):
    def map_section(self, name: str, value: object) -> MappedSection | None:
        """Map one known legacy section, or return None when the section is unknown."""


@dataclass(frozen=True)
class MigrationProposal:
    manifest: dict[str, object]
    report: dict[str, object]
    confirmation_digest: str


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _check_shape(value: object, limits: MigrationLimits) -> None:
    stack, nodes = [(value, 1)], 0
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if depth > limits.max_depth:
            raise MigrationError("legacy: nesting limit exceeded")
        if nodes > limits.max_nodes:
            raise MigrationError("legacy: node limit exceeded")
        if isinstance(item, dict):
            stack.extend((child, depth + 1) for child in item.values())
        elif isinstance(item, list):
            stack.extend((child, depth + 1) for child in item)


def _has_secret_key(value: object) -> bool:
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            if any(SECRET_KEY.search(str(key)) for key in item):
                return True
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return False


def _parse(plaintext: bytes, limits: MigrationLimits) -> dict[str, object]:
    if len(plaintext) > limits.max_plaintext_bytes:
        raise MigrationError("legacy: plaintext size limit exceeded")
    try:
        document = json.loads(plaintext.decode("utf-8"), object_pairs_hook=_no_duplicate_keys)
    except RecursionError:
        raise MigrationError("legacy: nesting limit exceeded") from None
    except (UnicodeDecodeError, ValueError):
        raise MigrationError("legacy: plaintext is not valid JSON without duplicate keys") from None
    _check_shape(document, limits)
    if not isinstance(document, dict):
        raise MigrationError("legacy: top-level value must be an object")
    return document


def _report_digest(manifest: dict[str, object], report: dict[str, object]) -> str:
    return hashlib.sha256(_canonical_json({"manifest": manifest, "report": report})).hexdigest()


def prepare_migration(
    data: bytes, password: str, decoder: LegacyDecoder, mapper: SectionMapper,
    *, limits: MigrationLimits = MigrationLimits(), now: Callable[[], str] = _now,
    new_id: Callable[[], uuid.UUID] = uuid.uuid4,
) -> MigrationProposal:
    """Run steps 1 to 7 in memory and return a proposal that still needs owner confirmation."""
    if not isinstance(data, bytes) or len(data) > limits.max_input_bytes:
        raise MigrationError("legacy: input size limit exceeded")
    if not decoder.detect(data):
        raise MigrationError("legacy: marker not recognized")
    if not isinstance(password, str) or not password:
        raise MigrationError("legacy: a password is required for this operation")
    try:
        plaintext = decoder.decrypt(data, password, limits)
    except AuthenticationError:
        raise AuthenticationError("legacy authentication failed") from None
    except MigrationError:
        raise
    except Exception:
        raise MigrationError("legacy: decoder failed") from None
    document = _parse(plaintext, limits)
    del plaintext

    timestamp = now()
    records, preserved, sections = [], {}, {}
    for name in sorted(document):
        value = document[name]
        mapped = mapper.map_section(name, value)
        if mapped is None:
            if _has_secret_key(value):
                sections[name] = {"mapped": 0, "preserved": 0, "omitted": 0, "rejected": 1}
            else:
                preserved[name] = copy.deepcopy(value)
                sections[name] = {"mapped": 0, "preserved": 1, "omitted": 0, "rejected": 0}
            continue
        for body in mapped.records:
            if any(key in body for key in FORBIDDEN_RECORD_FIELDS):
                raise MigrationError("mapping: a mapper must not set identity or revision history")
            record = copy.deepcopy(body)
            record.update({
                "id": str(new_id()), "revision_id": str(new_id()), "revision": 1, "change_kind": "create",
            })
            record.setdefault("state", "active")
            record.setdefault("created_at", timestamp)
            record.setdefault("modified_at", record["created_at"])
            record.setdefault("relations", [])
            record.setdefault("attachment_ids", [])
            record.setdefault("extensions", {})
            record["provenance"] = {"source_type": "imported", "captured_at": timestamp}
            records.append(record)
        sections[name] = {"mapped": len(mapped.records), "preserved": 0, "omitted": mapped.omitted,
                          "rejected": mapped.rejected}
    if not records:
        raise MigrationError("mapping: no record could be mapped")

    manifest = {
        "format": FORMAT_NAME, "format_version": FORMAT_VERSION, "package_id": str(new_id()),
        "created_at": timestamp, "profile": "self-contained", "history": {"mode": "current-only"},
        "selection": {"scope": "all", "closure": "complete", "root_record_ids": [record["id"] for record in records]},
        "records": records, "record_revisions": [], "attachments": [],
        "extensions": {LEGACY_EXTENSION: {"decoder": decoder.name, "preserved_sections": preserved}} if preserved
        else {LEGACY_EXTENSION: {"decoder": decoder.name}},
    }
    _validate(manifest, None)
    totals = {kind: sum(section[kind] for section in sections.values())
              for kind in ("mapped", "preserved", "omitted", "rejected")}
    report = {
        "decoder": decoder.name, "sections": sections, "totals": totals,
        "history": "revision 1 only; no earlier history fabricated",
        "d152_review_baseline": SUPPORTED_BASELINE,
        "claims": {"importable": "NOT_CLAIMED", "lossless": "NOT_CLAIMED", "security": "NOT_CLAIMED"},
        "requires_owner_confirmation": True,
    }
    return MigrationProposal(manifest, report, _report_digest(manifest, report))


def commit_migration(proposal: MigrationProposal, owner_confirmation: str, passphrase: str) -> bytes:
    """Step 7 and 8: write the in-memory package only after the owner confirms this exact proposal."""
    if not isinstance(owner_confirmation, str) or owner_confirmation != _report_digest(proposal.manifest, proposal.report):
        raise MigrationError("confirmation: owner confirmation does not match this proposal")
    if owner_confirmation != proposal.confirmation_digest:
        raise MigrationError("confirmation: proposal changed after it was reported")
    return write_portable_package(proposal.manifest, {}, passphrase)
