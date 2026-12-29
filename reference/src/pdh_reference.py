"""Synthetic-only pdh-secure-1 passphrase reference implementation."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import secrets
import struct
import uuid
from pathlib import Path
from typing import Callable

from argon2.low_level import Type, hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from rfc8785 import CanonicalizationError, dumps as jcs_dumps

MAGIC = b"PDHSEC01"
WIRE_VERSION = 1
MAX_HEADER_BYTES = 65_536
FRAME_LENGTH = struct.Struct(">Q")
HEADER_LENGTH = struct.Struct(">I")
RandomBytes = Callable[[int], bytes]


class PDHReferenceError(Exception):
    """Base error whose message intentionally contains no plaintext or secret."""


class FormatError(PDHReferenceError):
    pass


class AuthenticationError(PDHReferenceError):
    pass


class UnsupportedEnvelopeError(PDHReferenceError):
    pass


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _unb64url(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + ("=" * (-len(value) % 4)))


def _canonical_json(value: object) -> bytes:
    """Serialize I-JSON to RFC 8785 JCS bytes through a maintained library."""
    try:
        return jcs_dumps(value)
    except (CanonicalizationError, TypeError) as exc:
        raise FormatError("manifest or header is not canonicalizable I-JSON") from exc


def _wrap_context(package_id: uuid.UUID, envelope_id: uuid.UUID) -> bytes:
    return b"PDH-CEK-WRAP-1\x00" + package_id.bytes + envelope_id.bytes


def _derive_wrap_key(passphrase: str, salt: bytes, memory_kib: int, iterations: int, parallelism: int) -> bytes:
    if not isinstance(passphrase, str) or not passphrase:
        raise FormatError("passphrase must be non-empty")
    return hash_secret_raw(
        secret=passphrase.encode("utf-8"), salt=salt, time_cost=iterations,
        memory_cost=memory_kib, parallelism=parallelism, hash_len=32,
        type=Type.ID, version=19,
    )


def _load_header_validator():
    path = Path(__file__).resolve().parents[2] / "security" / "tools" / "validate_secure_header.py"
    spec = importlib.util.spec_from_file_location("pdh_d153_header_validator", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("the PDH security contract header validator is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate


def _validate_header(header: object) -> dict[str, object]:
    errors = _load_header_validator()(header)
    if errors:
        raise FormatError("invalid protected header: " + "; ".join(errors))
    assert isinstance(header, dict)
    return header


def _no_duplicate_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def create_package(
    manifest: dict[str, object], attachments: list[bytes], passphrase: str,
    *, random_bytes: RandomBytes = secrets.token_bytes,
) -> bytes:
    """Return a protected package from synthetic-only inputs, entirely in memory."""
    if not isinstance(manifest, dict) or any(not isinstance(item, bytes) for item in attachments):
        raise FormatError("manifest must be an object and attachments must be bytes")
    plaintexts = [_canonical_json(manifest), *attachments]
    if len(plaintexts) > 4_294_967_295:
        raise FormatError("too many objects")
    cek, prefix, salt, wrap_nonce = random_bytes(32), random_bytes(8), random_bytes(16), random_bytes(12)
    if any(len(value) != size for value, size in ((cek, 32), (prefix, 8), (salt, 16), (wrap_nonce, 12))):
        raise FormatError("random source returned an invalid length")
    package_id = uuid.UUID(bytes=random_bytes(16))
    envelope_id = uuid.UUID(bytes=random_bytes(16))
    wrap_key = _derive_wrap_key(passphrase, salt, 65_536, 3, 4)
    wrapped_cek = AESGCM(wrap_key).encrypt(wrap_nonce, cek, _wrap_context(package_id, envelope_id))
    header = {
        "format": "pdh-secure-1", "wire_version": WIRE_VERSION,
        "package_id": str(package_id), "cipher_suite": "AES-256-GCM",
        "nonce_prefix": _b64url(prefix), "object_count": len(plaintexts),
        "ciphertext_lengths": [len(plaintext) + 16 for plaintext in plaintexts],
        "envelopes": [{
            "envelope_id": str(envelope_id), "recipient_type": "passphrase",
            "algorithm": "Argon2id+AES-256-GCM",
            "argon2id": {
                "version": 19, "salt": _b64url(salt), "memory_kib": 65_536,
                "iterations": 3, "parallelism": 4, "wrap_nonce": _b64url(wrap_nonce),
                "wrapped_cek": _b64url(wrapped_cek),
            },
        }],
    }
    _validate_header(header)
    header_bytes = _canonical_json(header)
    if not 1 <= len(header_bytes) <= MAX_HEADER_BYTES:
        raise FormatError("header length is out of range")
    aad, cipher, frames = hashlib.sha256(header_bytes).digest(), AESGCM(cek), []
    for index, plaintext in enumerate(plaintexts):
        ciphertext = cipher.encrypt(prefix + index.to_bytes(4, "big"), plaintext, aad)
        frames.append(FRAME_LENGTH.pack(len(ciphertext)) + ciphertext)
    return MAGIC + bytes([WIRE_VERSION]) + HEADER_LENGTH.pack(len(header_bytes)) + header_bytes + b"".join(frames)


def _select_passphrase_envelope(header: dict[str, object]) -> dict[str, object]:
    envelopes = header.get("envelopes")
    assert isinstance(envelopes, list)
    for envelope in envelopes:
        if isinstance(envelope, dict) and envelope.get("recipient_type") == "passphrase":
            return envelope
    if any(isinstance(envelope, dict) and envelope.get("recipient_type") == "recipient" for envelope in envelopes):
        raise UnsupportedEnvelopeError("recipient HPKE envelope is not supported by this prealpha reference")
    raise FormatError("package has no passphrase envelope")


def open_package(package: bytes, passphrase: str) -> tuple[dict[str, object], list[bytes]]:
    """Authenticate and return a synthetic manifest plus attachments from memory."""
    if not isinstance(package, bytes) or len(package) < 13:
        raise FormatError("package is truncated")
    if package[:8] != MAGIC or package[8] != WIRE_VERSION:
        raise FormatError("unsupported package magic or wire version")
    header_length = HEADER_LENGTH.unpack(package[9:13])[0]
    if not 1 <= header_length <= MAX_HEADER_BYTES or len(package) < 13 + header_length:
        raise FormatError("header length is invalid")
    header_bytes = package[13:13 + header_length]
    try:
        header = json.loads(header_bytes.decode("utf-8"), object_pairs_hook=_no_duplicate_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise FormatError("header is not valid canonical JSON") from exc
    if _canonical_json(header) != header_bytes:
        raise FormatError("header is not canonical")
    header = _validate_header(header)
    cursor, frames = 13 + header_length, []
    lengths = header["ciphertext_lengths"]
    assert isinstance(lengths, list)
    for expected_length in lengths:
        if cursor + FRAME_LENGTH.size > len(package):
            raise FormatError("frame length is truncated")
        actual_length = FRAME_LENGTH.unpack(package[cursor:cursor + FRAME_LENGTH.size])[0]
        cursor += FRAME_LENGTH.size
        if actual_length != expected_length or cursor + actual_length > len(package):
            raise FormatError("frame length does not match header")
        frames.append(package[cursor:cursor + actual_length])
        cursor += actual_length
    if cursor != len(package):
        raise FormatError("package has trailing bytes")
    envelope = _select_passphrase_envelope(header)
    argon2id = envelope["argon2id"]
    assert isinstance(argon2id, dict)
    try:
        wrap_key = _derive_wrap_key(passphrase, _unb64url(str(argon2id["salt"])), int(argon2id["memory_kib"]), int(argon2id["iterations"]), int(argon2id["parallelism"]))
        cek = AESGCM(wrap_key).decrypt(_unb64url(str(argon2id["wrap_nonce"])), _unb64url(str(argon2id["wrapped_cek"])), _wrap_context(uuid.UUID(str(header["package_id"])), uuid.UUID(str(envelope["envelope_id"]))))
        aad, prefix, cipher = hashlib.sha256(header_bytes).digest(), _unb64url(str(header["nonce_prefix"])), AESGCM(cek)
        plaintexts = [cipher.decrypt(prefix + index.to_bytes(4, "big"), frame, aad) for index, frame in enumerate(frames)]
    except (InvalidTag, ValueError) as exc:
        raise AuthenticationError("package authentication failed") from exc
    try:
        manifest = json.loads(plaintexts[0].decode("utf-8"), object_pairs_hook=_no_duplicate_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise FormatError("manifest is not valid synthetic JSON") from exc
    if not isinstance(manifest, dict):
        raise FormatError("manifest must be an object")
    if _canonical_json(manifest) != plaintexts[0]:
        raise FormatError("manifest is not canonical")
    return manifest, plaintexts[1:]
