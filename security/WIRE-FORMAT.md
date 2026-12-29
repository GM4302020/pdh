# PDH Secure Wire Format

Status: `0.1.0-draft.1`.

This document fixes the interoperable byte layout for the `pdh-secure-1`
profile. It does not itself implement cryptography. the PDH reference implementation must use maintained
libraries, publish only synthetic test vectors, and pass the PDH security contract acceptance
plan before a compatibility claim.

## 1. Goals and non-goals

The format provides a bounded reader path, encrypted PDH content, authenticated
metadata, and streaming objects without readable personal data in its header.
It does not provide anonymous transport, recipient recall after plaintext is
delivered, a universal identity system, or an end-to-end encryption claim for a
host service.

## 2. File layout

All integer fields are unsigned big-endian.

| Offset | Field | Size | Rule |
| --- | --- | --- | --- |
| 0 | magic | 8 bytes | ASCII `PDHSEC01` |
| 8 | wire version | 1 byte | `0x01` |
| 9 | header length | 4 bytes | `1..65536` |
| 13 | protected header | header length | UTF-8 JCS JSON |
| variable | encrypted object frames | remainder | exactly `object_count` frames |

Each encrypted object frame is:

| Field | Size | Rule |
| --- | --- | --- |
| ciphertext length | 8 bytes | includes the 16-byte AES-GCM tag; bounded by the header |
| ciphertext and tag | declared length | one AES-256-GCM result |

Object `0` is always the encrypted PDH core manifest. Objects `1..n` are optional
attachment bytes. The encrypted manifest maps attachment IDs to object indexes;
the unencrypted header never contains those IDs, titles, file names, owner
information, or semantic domains.

## 3. Protected header

The header MUST conform to `schema/pdh-secure-header-0.1.schema.json`, be valid
I-JSON, and be serialized with [RFC 8785 JCS](https://www.rfc-editor.org/rfc/rfc8785).
The reader MUST reject non-canonical header bytes even when equivalent JSON can
be parsed.

The header contains only:

- format/wire identifiers and suite identifiers;
- a random opaque package UUID;
- the 64-bit random nonce prefix;
- ordered ciphertext lengths and object count; and
- one or more CEK-delivery envelopes.

For payload encryption, `header_aad` is the SHA-256 digest of the exact canonical
UTF-8 header bytes. Every object encrypts/decrypts with that 32-byte AAD.
Therefore a modified, reordered, or substituted header cannot authenticate the
payload.

## 4. CEK and nonce schedule

The writer obtains a fresh 32-byte CEK and a fresh 8-byte nonce prefix from a
cryptographically secure random generator for each immutable package. It
numbers objects from zero without gaps. For object index `i`, the AES-GCM nonce
is:

```text
nonce = package_nonce_prefix (8 bytes) || uint32be(i) (4 bytes)
```

The CEK is never reused for a second package. A reader rejects an `object_count`
greater than `4294967295`, a frame outside the declared count/length, or a nonce
that would be derived twice. This directly enforces the AES-GCM IV uniqueness
requirement in [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final).

The plaintext of object zero is a JCS-serialized PDH core package. Attachment
objects are raw bytes. No compression is permitted in this version.

## 5. CEK-delivery envelopes

The header must have at least one envelope. It may contain multiple envelopes
for the same CEK so an owner can choose multiple recovery paths. Every envelope
has a unique opaque `envelope_id` and a `recipient_type`.

### 5.1 Passphrase envelope

The writer derives a 32-byte wrapping key with Argon2id. The header records
algorithm version, random 16-byte-or-longer salt, memory KiB, iterations, and
parallelism. It wraps the CEK with AES-256-GCM using a fresh 12-byte nonce.
The wrapping AAD is exactly these concatenated bytes:

```text
ASCII("PDH-CEK-WRAP-1\\x00") || package_id UUID bytes || envelope_id UUID bytes
```

No passphrase, derived wrapping key, or CEK is serialized outside ciphertext.

### 5.2 Recipient envelope

The writer encrypts the CEK using a maintained RFC 9180 HPKE implementation.
The header names the registered HPKE suite and includes the encapsulated key and
ciphertext. The HPKE `info` value is the same byte context used for a
passphrase envelope. The recipient public-key fingerprint is opaque and is not
a human identity proof; the sending interface must verify the intended
recipient outside the file.

## 6. Required reader order

1. Verify magic, version, and every declared size before allocation.
2. Decode the header as UTF-8 and reject non-JCS or schema-invalid header data.
3. Check object count, ordered frame lengths, suite IDs, and parser limits.
4. Select a user-approved envelope and recover the CEK without logging secrets.
5. Derive `header_aad`, then authenticate/decrypt object zero before parsing it.
6. Validate the PDH core manifest before any attachment is opened.
7. Authenticate/decrypt a requested attachment only after its manifest policy
   and sharing grant permit it.

Any failure is all-or-nothing for import. A reader may report a non-sensitive
reason code but must not expose unauthenticated plaintext.

## 7. Synthetic interoperability fixtures

The header fixtures in `examples/` prove structural conformance only. They have
no keys, passwords, CEKs, ciphertext, personal data, or security value. the PDH reference implementation
will add published synthetic ciphertext vectors after the maintained reference
implementation and an independent review of its cryptographic use.

## 8. Normative references

- [RFC 8785 — JSON Canonicalization Scheme](https://www.rfc-editor.org/rfc/rfc8785)
- [RFC 9106 — Argon2](https://www.rfc-editor.org/rfc/rfc9106)
- [RFC 9180 — HPKE](https://www.rfc-editor.org/rfc/rfc9180)
- [NIST SP 800-38D — GCM](https://csrc.nist.gov/pubs/sp/800/38/d/final)
