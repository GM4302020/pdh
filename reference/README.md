# PDH Reference Reader/Writer

Status: `0.1.0-prealpha.2`.

This is a synthetic-only reference implementation of the `pdh-secure-1`
wire-format contract. It exists to exercise the PDH security contract design before any private
case study. It is not a production package, an end-to-end encryption feature,
or a host integration.

All PDH work follows the portable, owner-controlled knowledge principle in
`../pdh-d149-charter/GOVERNING-PRINCIPLE.md`.

## Supported profile

- AES-256-GCM object encryption through `cryptography`.
- Argon2id passphrase envelope through `argon2-cffi`.
- RFC 8785 JCS canonicalization through `rfc8785`.
- Bounded `pdh-secure-1` header validation from the PDH security contract.
- In-memory writer/reader only; it creates no plaintext temporary files.
- PDH core portable-data layer (`src/pdh_portable.py`): the writer validates the
  manifest with the PDH core reference validator before encryption, and the reader
  repeats that validation after authentication. Every `embedded` attachment
  descriptor maps to exactly one encrypted object, in manifest order, with its
  exact byte length and SHA-256 digest; `external` descriptors carry no bytes.
  All five PDH core examples round-trip. The reader returns a layer report whose
  `security` value is always `NOT_CLAIMED`.
- The layer is pinned to PDH core review baseline 1 and stops when the PDH core
  schema or validator differs from that baseline.
- Format-independent legacy migration pipeline (`src/pdh_migration.py`): the
  safe sequence of `../core/MIGRATION-PDH1.md` section 2 around a
  pluggable decoder and section mapper, with input, plaintext, nesting, node
  and duplicate-key limits, revision 1 only, a mapped/preserved/omitted/rejected
  report, rejection of secret-like sections, and an owner confirmation bound to
  the exact proposal before an in-memory package is written.

## Explicit limitations

- No PDH1 decoder exists. The PDH1 byte definition is not in this repository,
  so the migration tests use a synthetic, test-only legacy format and every
  migration report states `importable` and `lossless` as `NOT_CLAIMED`.
- Building a selected excerpt from a larger hub is export tooling work; this layer
  writes and reads a package whose manifest is already selected.
- Only a passphrase envelope is implemented. A recipient HPKE envelope is
  rejected as unsupported; no weaker substitute is used.
- This directory contains no real records, credentials, keys, or passphrases.

## Local test

Install the exact dependencies listed in `requirements.txt` in an isolated
environment, then run:

```text
python -B -m unittest discover -s tests -v
```

All generated packages in the tests remain in memory.

`test-vectors/` contains two explicitly public, non-deployable synthetic vectors
that are regenerated and verified by the tests: `001` at container level and
`002` with the PDH core `self-contained` example at portable-data level. `DEPENDENCY-PROVENANCE.md`
records the pinned test dependencies and their review boundary.
