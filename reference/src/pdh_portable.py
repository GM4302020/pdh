"""PDH core portable-data layer over the synthetic-only pdh-secure-1 reference (reference implementation).

The writer validates a PDH Portable Data manifest with the PDH core reference validator
before encryption and binds every embedded attachment descriptor to exactly one
encrypted object, in manifest order, with its exact byte length and SHA-256 digest.
The reader authenticates first, then repeats the same validation and binding.

The layer is pinned to PDH core review baseline 1: it refuses to run when the PDH core
schema or validator differs from the digests frozen in that baseline. Error
messages name only the failed layer and never contain plaintext or secrets.
Passing every layer is not a security claim; security evidence belongs to the PDH security contract.
"""

from __future__ import annotations

import functools
import hashlib
import importlib.util
import secrets
from pathlib import Path
from typing import Mapping

from pdh_reference import FormatError, RandomBytes, create_package, open_package

DRAFT_ROOT = Path(__file__).resolve().parents[2] / "core"
SUPPORTED_BASELINE = 1
PINNED_FILES = ("schema/pdh-package-0.1.schema.json", "tools/validate.py")


class PortableDataError(FormatError):
    """A PDH core layer failed; the message names the layer and never carries plaintext."""


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise PortableDataError("baseline: PDH core module is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@functools.lru_cache(maxsize=None)
def _d152_validator(draft_root: str):
    root = Path(draft_root)
    suffix = hashlib.sha256(str(root.resolve()).encode("utf-8")).hexdigest()[:12]
    baseline_tool = _load_module(root / "tools" / "review_baseline.py", f"pdh_d152_review_baseline_{suffix}")
    recorded = baseline_tool.recorded()
    if recorded.get("baseline") != SUPPORTED_BASELINE:
        raise PortableDataError("baseline: PDH core review baseline is not the supported baseline 1")
    for relative in PINNED_FILES:
        if baseline_tool.digest(relative) != recorded["files"].get(relative):
            raise PortableDataError("baseline: PDH core schema or validator changed since review baseline 1")
    return _load_module(root / "tools" / "validate.py", f"pdh_d152_validator_{suffix}")


def _validate(manifest: object, draft_root: Path | None) -> list[dict[str, object]]:
    validator = _d152_validator(str(draft_root or DRAFT_ROOT))
    if not isinstance(manifest, dict):
        raise PortableDataError("manifest failed PDH core schema validation")
    try:
        validator.validate_manifest(manifest)
    except validator.ConformanceError as exc:
        layer_message = str(exc)
        if layer_message.startswith("schema:"):
            raise PortableDataError("manifest failed PDH core schema validation") from None
        raise PortableDataError(f"manifest failed PDH core {layer_message}") from None
    return [attachment for attachment in manifest["attachments"] if attachment["disposition"] == "embedded"]


def _check_member(descriptor: dict[str, object], data: object) -> None:
    if not isinstance(data, bytes):
        raise PortableDataError("blob: embedded member must be bytes")
    if len(data) != descriptor["byte_length"]:
        raise PortableDataError("blob: byte length mismatch")
    if hashlib.sha256(data).hexdigest() != descriptor["sha256"]:
        raise PortableDataError("blob: digest mismatch")


def write_portable_package(
    manifest: dict[str, object], members: Mapping[str, bytes], passphrase: str,
    *, random_bytes: RandomBytes = secrets.token_bytes, draft_root: Path | None = None,
) -> bytes:
    """Validate a PDH core manifest and its embedded members, then encrypt them in memory."""
    embedded = _validate(manifest, draft_root)
    expected_paths = [str(descriptor["member_path"]) for descriptor in embedded]
    if set(members) - set(expected_paths):
        raise PortableDataError("blob: member has no embedded descriptor")
    if set(expected_paths) - set(members):
        raise PortableDataError("blob: embedded member is missing")
    for descriptor, path in zip(embedded, expected_paths):
        _check_member(descriptor, members[path])
    return create_package(manifest, [members[path] for path in expected_paths], passphrase, random_bytes=random_bytes)


def read_portable_package(
    package: bytes, passphrase: str, *, draft_root: Path | None = None,
) -> tuple[dict[str, object], dict[str, bytes], dict[str, object]]:
    """Authenticate, then return the manifest, its embedded members, and a layer report."""
    manifest, objects = open_package(package, passphrase)
    embedded = _validate(manifest, draft_root)
    if len(objects) != len(embedded):
        raise PortableDataError("blob: container object count does not match embedded descriptors")
    members: dict[str, bytes] = {}
    for descriptor, data in zip(embedded, objects):
        _check_member(descriptor, data)
        members[str(descriptor["member_path"])] = data
    report = {
        "container": "PASS", "schema": "PASS", "semantic": "PASS", "blob": "PASS",
        "embedded_objects": len(objects), "d152_review_baseline": SUPPORTED_BASELINE,
        "security": "NOT_CLAIMED",
    }
    return manifest, members, report
