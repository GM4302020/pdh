# PDH1 compatibility boundary

Status: local review draft. No real PDH1 file was opened or transformed while
preparing this document.

## 1. Known prototype boundary

The earlier prototype uses a `PDH1` marker, a JSON header, password-based key
derivation, compressed JSON content, and authenticated encryption. That prototype
combines physical container choices and application data without a stable public
logical schema.

PDH1 MUST therefore be treated as a legacy import source, not as evidence that
PDH Portable Data 0.1 encryption has been selected or audited.

## 2. Safe migration sequence

1. Detect the `PDH1` marker without trying passwords or reading unrelated files.
2. Obtain the password directly from the user for this import operation.
3. Authenticate and decrypt in memory. Authentication failure MUST produce no
   plaintext output and MUST NOT fall back to unauthenticated parsing.
4. Parse the legacy JSON under explicit size, nesting, and resource limits.
5. Map known fields to versioned PDH record types.
6. Preserve unknown valid fields under a URI-named legacy extension when that
   does not expose secrets or executable content.
7. Produce a migration report with counts of mapped, preserved, omitted, and
   rejected values. Require user confirmation before saving the new package.
8. Erase temporary plaintext buffers where the platform permits and never write
   a plaintext intermediate file by default.

## 3. Compatibility claims

`importable` means a tested reader can authenticate, parse, map, and report a
specific PDH1 fixture. It does not mean byte-for-byte round trip.

`lossless` may be claimed only when an automated round-trip test proves that all
semantically relevant values survive. No such claim is made by this draft.

Exporting new data back to PDH1 is out of scope because the legacy structure may
discard typed relations, provenance, partial-export semantics, and extension
data.

PDH1 content imported into this draft starts as revision 1 with a new
`revision_id` and `change_kind: create`. A migrator MUST NOT fabricate earlier
revision history. Later updates follow the normal minimum fallback rule. If a
PDH1 source contains application-specific history, mapping it requires a
separately documented adapter and synthetic ordering and restore tests.

## 4. Required fixtures before implementation

The future compatibility suite needs only synthetic fixtures: correct password,
wrong password, modified header, modified ciphertext, truncated input, oversized
header, excessive decompression, unknown fields, and a representative mapping for
each legacy section. Real personal files MUST NOT become test fixtures.
