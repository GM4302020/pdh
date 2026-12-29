# PDH Threat Model

Status: `0.1.0-draft.1`.

This model applies to a protected `.pdh` package, its reader/writer, and a
future host integration. It uses synthetic data only. Controls below are
requirements, not evidence that they have already been implemented.

| Threat | Required control | Evidence before real-data use | Residual limit |
| --- | --- | --- | --- |
| A copied file is read by a stranger | AEAD encryption; a key-delivery envelope; no sensitive header fields | Wrong passphrase/key cannot expose a byte; ciphertext/header mutation is rejected | Weak or disclosed passphrases remain vulnerable |
| Offline password guessing | Argon2id, random salt, calibrated cost, rate/size limits | Known test vectors and parameter rejection tests | A low-entropy passphrase is never made strong by format alone |
| Ciphertext/header tampering | Authenticate every protected header and object before parsing | Bit-flip tests fail closed with no partial import | Authenticated integrity does not prove who authored content |
| Wrong recipient receives a package | Explicit audience, verified recipient key outside the package, confirmation UI | Recipient/key mismatch and expiry tests | A recipient can copy plaintext after decryption |
| A grant is revoked after export | Explain non-recall limit; enforce future access only at cooperating endpoints | UI and audit tests state scope/expiry/revocation outcome | Offline copies cannot be remotely erased |
| Key loss or support impersonation | No silent master key; explicit recovery choices; support cannot request secrets | Recovery/loss flows are tested and documented | Losing all recovery paths can make data unrecoverable |
| Backend breach | Keep DEKs away from routine service storage; service-specific data contract | Architecture review and negative test that import/linking does not upload keys | Endpoint compromise and authorized server processing need separate controls |
| Malicious package or attachment | Validate schema and limits before parse/decrypt/use; no auto-fetch | Oversize, recursion, decompression, malformed relation and hostile-link tests | A valid document can still contain misleading human content |
| Model/tool prompt injection | Treat imported content as data; scope tools by explicit grants | Tests show records cannot create tool authority | A user may still explicitly authorize a dangerous action |
| Rollback or stale overwrite | PDH core immutable revisions and `expected_revision` conflict handling | Conflict, restore, missing-history, and parent-chain tests | A user can intentionally restore older knowledge |
| Metadata leakage | Encrypt names, titles, owners, domains, and attachment names; minimize header | Header inspection contains no personal fields | File size, timing, and recipient routing may still reveal information |
| Dependency or build compromise | Pinned dependencies, review, reproducible test vectors, independent review | SBOM/provenance and clean build verification | Supply-chain risk cannot be reduced to zero |

## Explicitly out of scope

- A device already controlled by malware while it decrypts plaintext.
- A recipient who intentionally republishes, screenshots, or manually copies
  authorized plaintext.
- Legal enforcement of a recipient's promise after a file leaves the owner.
- Training, retention, or safety behavior of a third-party AI provider; this
  must be disclosed and consented to by the service that sends data to it.
- Recovery of a package when every owner-selected recovery factor is lost.

## Security-review questions

1. Does the wire format reveal only the minimum header fields?
2. Does every code path authenticate before parsing or exposing plaintext?
3. Can a nonce ever repeat under the same AES-GCM key?
4. Is every import bounded before allocation and before external access?
5. Can an account link occur without the authenticated owner's affirmative
   consent?
6. Is every privacy/security statement tied to a testable scope and current
   evidence?
