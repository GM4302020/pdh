# the PDH security contract Acceptance Plan

Status: `0.1.0-draft.1`.

All fixtures in this plan MUST be synthetic. Passing this plan is a gate for a
reference implementation, not a license to import a real user's package.

## Current the PDH security contract design evidence

- [x] The protected header and streaming wire layout are specified in
  `WIRE-FORMAT.md`.
- [x] A synthetic header schema and structural validator reject a readable
  personal field and a mismatched frame count.
- [x] A synthetic sharing-grant schema and validator reject a model grant that
  lacks required disclosure and copy-limit acknowledgement.
- [ ] A maintained-library writer/reader and deterministic synthetic ciphertext
  vectors are the PDH reference implementation work.
- [ ] Independent cryptographic review is required before real personal data or
  a security compatibility claim.

## A. Contract review

- [ ] An independent reviewer confirms that every normative requirement has an
  implementation owner or an explicit deferral.
- [ ] The byte layout, canonical serialization, algorithm identifiers, and test
  vectors are published before any compatibility claim.
- [ ] Legal owner, copyright notices, third-party attribution, and license
  boundary are reviewed before a public repository is created.

## B. Cryptographic negative tests

- [ ] A correct synthetic package decrypts only with its intended key path.
- [ ] A wrong passphrase, wrong recipient private key, and missing envelope
  fail closed with no plaintext output.
- [ ] One-bit mutations of header, envelope, nonce, ciphertext, and tag fail.
- [ ] A duplicate nonce under a DEK, unknown critical algorithm, invalid KDF
  parameter, and excessive KDF cost are rejected before expensive work.
- [ ] A package with a renamed or substituted attachment fails its digest and
  authenticated-object checks.

## C. Authorization and lifecycle tests

- [ ] Deny-by-default: an unspecified record/attachment/action is not shared.
- [ ] Scope, recipient, action, purpose, expiry, history, and attachment choices
  are shown before a grant is created.
- [ ] An expired or wrong-audience grant is rejected.
- [ ] Revocation messaging distinguishes future cooperating access from an
  already-exported copy.
- [ ] Recovery, key rotation, all-factor loss, restore, and hard erasure each
  have a truthful result and audit event without secret material.

## D. Parser, performance, and privacy tests

- [ ] Limits reject overlarge record counts, attachment sizes, nesting, relation
  closure, decompression output, and declared lengths without partial import.
- [ ] The reader creates no plaintext temporary file and emits no plaintext or
  secret to normal logs/telemetry.
- [ ] 27,001 synthetic records/files remain within a published memory and
  latency budget on the reference target; p50/p95 and hardware are recorded.
- [ ] Header-only inspection proves that owner, title, contact, domain, and
  readable attachment-name fields are absent.

## E. Host-specific gate

- [ ] A synthetic package cannot auto-link to an account by matching data.
- [ ] The authenticated owner sees and accepts an explicit binding summary.
- [ ] No passphrase, private key, raw DEK, recovery material, or unencrypted
  package is transmitted during account linking.
- [ ] Any future server store, AI processing, local cache, retention, deletion,
  or backup is described by the relevant host service data contract.

## Evidence record

Future reference-implementation and host test reports MUST record the implementation version,
operating system, dependency versions, synthetic fixture digest, test result,
and reviewer. They MUST NOT contain personal content, keys, passwords, or
access tokens.
