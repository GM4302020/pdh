#!/usr/bin/env python3
"""Dependency-free structural validator for synthetic PDH sharing grants."""

from __future__ import annotations

import json
import sys
import uuid
from datetime import datetime
from pathlib import Path

ALLOWED_AUDIENCES = {"person", "application", "model", "service"}
ALLOWED_ACTIONS = {"read", "copy", "derive", "export", "write"}
ALLOWED_RELATIONS = {"none", "selected-only", "closure"}
ALLOWED_STATUSES = {"active", "revoked", "expired"}
REQUIRED = {
    "grant_id", "issuer_principal_id", "audience", "selection", "actions",
    "purpose", "issued_at", "expires_at", "status", "acknowledgements",
}


def parse_uuid(value: object, field: str, errors: list[str]) -> None:
    try:
        uuid.UUID(str(value))
    except (TypeError, ValueError):
        errors.append(f"{field} must be a UUID")


def parse_time(value: object, field: str, errors: list[str]) -> datetime | None:
    if not isinstance(value, str):
        errors.append(f"{field} must be an RFC 3339 timestamp or null")
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{field} must be an RFC 3339 timestamp")
        return None


def validate(grant: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(grant, dict):
        return ["grant must be a JSON object"]
    missing = REQUIRED - set(grant)
    if missing:
        errors.append("missing required field(s): " + ", ".join(sorted(missing)))
    unknown = set(grant) - REQUIRED - {"ai_processing"}
    if unknown:
        errors.append("unknown field(s): " + ", ".join(sorted(unknown)))
    parse_uuid(grant.get("grant_id"), "grant_id", errors)
    if not isinstance(grant.get("issuer_principal_id"), str) or not grant.get("issuer_principal_id", "").strip():
        errors.append("issuer_principal_id must be a non-empty string")

    audience = grant.get("audience")
    if not isinstance(audience, dict):
        errors.append("audience must be an object")
        audience = {}
    kind = audience.get("kind")
    if kind not in ALLOWED_AUDIENCES:
        errors.append("audience.kind is invalid")
    if audience.get("verification") != "verified":
        errors.append("audience.verification must be verified")
    if not isinstance(audience.get("principal_id"), str) or not audience.get("principal_id", "").strip():
        errors.append("audience.principal_id must be a non-empty string")

    selection = grant.get("selection")
    if not isinstance(selection, dict):
        errors.append("selection must be an object")
        selection = {}
    records = selection.get("record_ids")
    attachments = selection.get("attachment_ids")
    if not isinstance(records, list) or not isinstance(attachments, list):
        errors.append("selection record_ids and attachment_ids must be arrays")
        records, attachments = [], []
    if not records and not attachments:
        errors.append("selection must include at least one record or attachment")
    for field, values in (("record_ids", records), ("attachment_ids", attachments)):
        if len({str(value) for value in values}) != len(values):
            errors.append(f"selection.{field} contains a duplicate")
        for value in values:
            parse_uuid(value, f"selection.{field}", errors)
    if not isinstance(selection.get("include_history"), bool):
        errors.append("selection.include_history must be boolean")
    if selection.get("include_relations") not in ALLOWED_RELATIONS:
        errors.append("selection.include_relations is invalid")

    actions = grant.get("actions")
    if not isinstance(actions, list) or not actions:
        errors.append("actions must be a non-empty array")
        actions = []
    if any(action not in ALLOWED_ACTIONS for action in actions):
        errors.append("actions contains an invalid action")
    if len(set(actions)) != len(actions):
        errors.append("actions contains a duplicate")
    if not isinstance(grant.get("purpose"), str) or not grant.get("purpose", "").strip():
        errors.append("purpose must be a non-empty string")
    if grant.get("status") not in ALLOWED_STATUSES:
        errors.append("status is invalid")

    issued_at = parse_time(grant.get("issued_at"), "issued_at", errors)
    expires_at_raw = grant.get("expires_at")
    expires_at = None if expires_at_raw is None else parse_time(expires_at_raw, "expires_at", errors)
    if issued_at and expires_at and expires_at <= issued_at:
        errors.append("expires_at must be later than issued_at")

    acknowledgements = grant.get("acknowledgements")
    if not isinstance(acknowledgements, dict) or acknowledgements.get("recipient_copy_limit_acknowledged") is not True:
        errors.append("recipient copy-limit acknowledgement must be true")
    ai_processing = grant.get("ai_processing")
    if kind == "model" and not isinstance(ai_processing, dict):
        errors.append("model audience requires ai_processing disclosure")
    if isinstance(ai_processing, dict):
        if not isinstance(ai_processing.get("plaintext_leaves_device"), bool):
            errors.append("ai_processing.plaintext_leaves_device must be boolean")
        if not isinstance(ai_processing.get("provider_retention_disclosed"), bool):
            errors.append("ai_processing.provider_retention_disclosed must be boolean")
        if not isinstance(ai_processing.get("policy_url"), str) or not ai_processing["policy_url"].startswith(("https://", "http://")):
            errors.append("ai_processing.policy_url must be an HTTP(S) URL")
    return errors


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_sharing_grant.py PATH", file=sys.stderr)
        return 2
    try:
        grant = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"invalid JSON: {exc}", file=sys.stderr)
        return 2
    errors = validate(grant)
    if errors:
        print(json.dumps({"result": "INVALID", "errors": errors}, indent=2))
        return 1
    print(json.dumps({"result": "VALID", "grant_id": grant["grant_id"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
