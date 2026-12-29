#!/usr/bin/env python3
"""Structural validator for synthetic pdh-secure-1 headers.

This validates the bounded, non-sensitive header contract. It does not perform
Argon2, HPKE, AES-GCM, or JSON Canonicalization Scheme cryptography; that work
belongs to the maintained-library reference implementation in the PDH reference implementation.
"""

from __future__ import annotations

import base64
import json
import sys
import uuid
from pathlib import Path

MAX_OBJECTS = 4_294_967_295
MAX_CIPHERTEXT = 1_099_511_627_776
REQUIRED = {
    "format", "wire_version", "package_id", "cipher_suite", "nonce_prefix",
    "object_count", "ciphertext_lengths", "envelopes",
}
SENSITIVE_HEADER_FIELDS = {
    "owner", "owner_id", "account", "account_id", "email", "title",
    "caption", "semantic_domain", "record_id", "attachment_id", "filename",
    "file_name", "display_name", "nickname", "contact",
}


def parse_object_without_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    output: dict[str, object] = {}
    for key, value in pairs:
        if key in output:
            raise ValueError(f"duplicate JSON key: {key}")
        output[key] = value
    return output


def b64url_length(value: object, expected_bytes: int) -> bool:
    if not isinstance(value, str):
        return False
    try:
        padding = "=" * (-len(value) % 4)
        decoded = base64.urlsafe_b64decode(value + padding)
    except (ValueError, UnicodeEncodeError):
        return False
    return len(decoded) == expected_bytes


def validate(header: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(header, dict):
        return ["header must be a JSON object"]
    missing = REQUIRED - set(header)
    if missing:
        errors.append("missing required field(s): " + ", ".join(sorted(missing)))
    unknown = set(header) - REQUIRED
    if unknown:
        errors.append("unknown or sensitive header field(s): " + ", ".join(sorted(unknown)))
    sensitive = SENSITIVE_HEADER_FIELDS & set(header)
    if sensitive:
        errors.append("header contains a prohibited personal field: " + ", ".join(sorted(sensitive)))
    if header.get("format") != "pdh-secure-1":
        errors.append("format must be pdh-secure-1")
    if header.get("wire_version") != 1:
        errors.append("wire_version must be 1")
    try:
        uuid.UUID(str(header.get("package_id")))
    except (TypeError, ValueError):
        errors.append("package_id must be a UUID")
    if header.get("cipher_suite") != "AES-256-GCM":
        errors.append("cipher_suite must be AES-256-GCM")
    if not b64url_length(header.get("nonce_prefix"), 8):
        errors.append("nonce_prefix must be an 8-byte base64url value")

    object_count = header.get("object_count")
    lengths = header.get("ciphertext_lengths")
    if not isinstance(object_count, int) or not 1 <= object_count <= MAX_OBJECTS:
        errors.append("object_count is out of range")
    if not isinstance(lengths, list):
        errors.append("ciphertext_lengths must be an array")
        lengths = []
    if isinstance(object_count, int) and len(lengths) != object_count:
        errors.append("ciphertext_lengths must have one entry per object")
    for length in lengths:
        if not isinstance(length, int) or not 16 <= length <= MAX_CIPHERTEXT:
            errors.append("ciphertext length is out of range")
            break

    envelopes = header.get("envelopes")
    if not isinstance(envelopes, list) or not envelopes:
        errors.append("envelopes must be a non-empty array")
        envelopes = []
    seen_ids: set[str] = set()
    for envelope in envelopes:
        if not isinstance(envelope, dict):
            errors.append("every envelope must be an object")
            continue
        envelope_id = envelope.get("envelope_id")
        try:
            normalized_id = str(uuid.UUID(str(envelope_id)))
        except (TypeError, ValueError):
            errors.append("envelope_id must be a UUID")
            normalized_id = ""
        if normalized_id in seen_ids:
            errors.append("envelope_id must be unique")
        seen_ids.add(normalized_id)
        recipient_type = envelope.get("recipient_type")
        if recipient_type == "passphrase":
            validate_passphrase_envelope(envelope, errors)
        elif recipient_type == "recipient":
            validate_recipient_envelope(envelope, errors)
        else:
            errors.append("recipient_type must be passphrase or recipient")
    return errors


def validate_passphrase_envelope(envelope: dict[str, object], errors: list[str]) -> None:
    if envelope.get("algorithm") != "Argon2id+AES-256-GCM":
        errors.append("passphrase envelope algorithm is invalid")
    if "hpke" in envelope:
        errors.append("passphrase envelope must not contain hpke")
    argon2id = envelope.get("argon2id")
    if not isinstance(argon2id, dict):
        errors.append("passphrase envelope requires argon2id")
        return
    if argon2id.get("version") != 19:
        errors.append("argon2id version must be 19")
    if not isinstance(argon2id.get("memory_kib"), int) or argon2id["memory_kib"] < 8192:
        errors.append("argon2id memory_kib is too low")
    if not isinstance(argon2id.get("iterations"), int) or argon2id["iterations"] < 1:
        errors.append("argon2id iterations is invalid")
    if not isinstance(argon2id.get("parallelism"), int) or argon2id["parallelism"] < 1:
        errors.append("argon2id parallelism is invalid")
    if not isinstance(argon2id.get("salt"), str) or len(argon2id["salt"]) < 22:
        errors.append("argon2id salt must encode at least 16 bytes")
    if not b64url_length(argon2id.get("wrap_nonce"), 12):
        errors.append("argon2id wrap_nonce must be a 12-byte base64url value")
    if not isinstance(argon2id.get("wrapped_cek"), str) or len(argon2id["wrapped_cek"]) < 24:
        errors.append("argon2id wrapped_cek is missing")


def validate_recipient_envelope(envelope: dict[str, object], errors: list[str]) -> None:
    if not isinstance(envelope.get("algorithm"), str) or not envelope["algorithm"].startswith("HPKE-"):
        errors.append("recipient envelope algorithm must name an HPKE suite")
    if "argon2id" in envelope:
        errors.append("recipient envelope must not contain argon2id")
    hpke = envelope.get("hpke")
    if not isinstance(hpke, dict):
        errors.append("recipient envelope requires hpke")
        return
    for field in ("suite", "recipient_key_fingerprint", "encapsulated_key", "ciphertext"):
        if not isinstance(hpke.get(field), str) or not hpke[field]:
            errors.append(f"hpke.{field} is required")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_secure_header.py PATH", file=sys.stderr)
        return 2
    try:
        header = json.loads(
            Path(sys.argv[1]).read_text(encoding="utf-8"),
            object_pairs_hook=parse_object_without_duplicates,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"invalid JSON: {exc}", file=sys.stderr)
        return 2
    errors = validate(header)
    if errors:
        print(json.dumps({"result": "INVALID", "errors": errors}, indent=2))
        return 1
    print(json.dumps({"result": "VALID", "package_id": header["package_id"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
