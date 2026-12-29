# Public Synthetic Test Vectors

Files in this directory contain deliberately public test-only material. They
are not passwords, recovery phrases, encryption keys, user records, or examples
that may be reused by an application. Their only purpose is repeatable
interoperability testing.

The reference tests regenerate each vector from a deterministic public byte
stream and verify its SHA-256 digest, then authenticate and decrypt it entirely
in memory. Production code must reject these exact vector package IDs.

- `pdh-secure-1-passphrase-001.json`: container level only; its manifest is not
  a PDH core package.
- `pdh-secure-1-portable-002.json`: the PDH core review baseline 1
  `self-contained` example and its attachment, written and read through the
  portable-data layer.
