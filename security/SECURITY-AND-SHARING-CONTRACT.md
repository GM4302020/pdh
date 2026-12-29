# PDH Security and Sharing Contract

Status: `0.1.0-draft.1`
Audience: implementers, independent reviewers, and service integrators.

This document defines the minimum security and sharing contract for a PDH
implementation. Capitalized terms such as **MUST** and **MUST NOT** are
normative. The portable semantic model, revision model, and attachment model
remain defined by PDH core.

## 1. Honest security boundary

PDH protects a package only while it is encrypted and the decryption key is not
available to an attacker. It cannot protect plaintext after an authorized
recipient exports, screenshots, copies, or sends it to another service. It also
cannot make a compromised device, a malicious recipient, or an unaudited model
safe.

An implementation MUST NOT describe itself as "unhackable", "private by
default" without stating its actual controls, or "end-to-end encrypted" merely
because a file has a password. A host service may make an end-to-end
encryption claim only when its client-side protocol, endpoints, key lifecycle,
and implementation have separately met the evidence requirements in Section 9.

## 2. Two distinct forms

1. **Plain interoperable document**: the PDH core JSON form. It is allowed only
   for synthetic fixtures, explicitly public material, or a user who knowingly
   exports plaintext. It MUST carry a visible `security.mode: "none"` marker.
2. **Protected PDH package**: a `.pdh` encrypted envelope containing a complete
   PDH core document and selected attachment bytes. This is the only form suitable
   for personal data transfer or storage.

The extension is `.pdh`; the extension alone proves nothing. A reader MUST
inspect and validate the protected header before it parses any content.

## 3. Protected-package profile `pdh-secure-1`

`pdh-secure-1` is a specified envelope, not a license to invent cryptography.
The deterministic byte layout and header schema are in `WIRE-FORMAT.md` and
`schema/pdh-secure-header-0.1.schema.json`. the PDH reference implementation owns the maintained-library
implementation and published synthetic ciphertext test vectors.

### 3.1 Minimum protected header

The header MUST contain only the minimum information needed to select a parser
and recover a key:

- format identifier and format version;
- selected cryptographic suite and KDF parameters;
- non-sensitive package identifier;
- encrypted-key envelopes; and
- object descriptors needed for streaming decryption.

The header MUST NOT contain the owner name, account identifier, record titles,
semantic domains, contact data, or a readable attachment name. The complete
header is authenticated as AEAD additional authenticated data (AAD).

### 3.2 Mandatory baseline suite

The first interoperable suite MUST use maintained, well-reviewed libraries and
the following primitives:

- a cryptographically random 256-bit content-encryption key (CEK) for every
  protected package;
- AES-256-GCM for authenticated encryption of the manifest and every encrypted
  object;
- a unique 96-bit nonce for every AES-GCM operation under a CEK, constructed
  exactly as `package_nonce_prefix || object_index` by `WIRE-FORMAT.md`;
- a 128-bit authentication tag; and
- SHA-256 only for content addressing and integrity indexing, never as a
  password hash or encryption substitute.

An attachment MUST be encrypted as its own AEAD object. A reader MUST
authenticate an object before exposing any of its plaintext. It MUST reject
unknown critical algorithms, an out-of-range or repeated object index,
unauthenticated headers, oversized declared lengths, and malformed object
ordering.

One fresh CEK belongs to one immutable package only. The 64-bit random package
nonce prefix plus a monotonically assigned 32-bit object index makes every
nonce unique under that CEK without coordinating counters across devices. A
writer MUST refuse more than `2^32 - 1` objects. Compression is off by default.
If a later profile permits compression, it happens before encryption, MUST be
bounded before allocation, and MUST document that ciphertext length can still
reveal an approximate plaintext size.

References: [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final),
[OWASP Cryptographic Storage](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html).

### 3.3 Key delivery

Every protected package MUST have at least one key-delivery envelope. The
baseline permits exactly these two interoperable choices:

- **Passphrase envelope**: derive a key with Argon2id using a unique random
  salt of at least 128 bits. The header stores every KDF parameter, salt, and
  algorithm version. The reference implementation MUST calibrate work factors
  on the target device, enforce a memory/time ceiling, and permit later
  strengthening without changing plaintext data.
- **Recipient envelope**: wrap the DEK to an explicit recipient public key
  using an RFC 9180 HPKE suite implemented by a maintained library. The
  recipient identity shown to a user MUST be verified outside the package; HPKE
  base mode alone does not authenticate a sender.

Passwords, private keys, raw DEKs, recovery phrases, bearer tokens, and
Host access tokens MUST NOT be embedded in a package, source repository,
logs, URLs, crash reports, or analytics. An implementation MUST use a
cryptographically secure random generator and MUST not derive keys from
nicknames, user IDs, timestamps, or package IDs.

The only exception is a clearly labelled, non-deployable cryptographic test
vector. Its values MUST be independently invented, public, synthetic, and have
no security value; it MUST live only under a `test-vectors/` path, never be a
default, and be rejected from production configuration. A test vector is proof
of interoperability, not a usable recovery method or a secret.

References: [RFC 9106 (Argon2)](https://www.rfc-editor.org/rfc/rfc9106),
[RFC 9180 (HPKE)](https://www.rfc-editor.org/rfc/rfc9180), and
[OWASP Key Management](https://cheatsheetseries.owasp.org/cheatsheets/Key_Management_Cheat_Sheet.html).

### 3.4 Key custody, recovery, rotation, and loss

PDH has no silent master key and no compulsory provider escrow. The owner
chooses which recovery mechanism exists. A product MAY offer a separately
protected recovery key, a device-backed key, or an explicitly configured
trusted recovery recipient; it MUST show the owner what that choice means
before activation.

A provider-held recovery key, if ever offered, is a separate opt-in service
with its own threat model and is not part of `pdh-secure-1`.

Rotation creates a new protected package or rewraps an object under a new DEK
and new key envelope. It never silently weakens KDF parameters. If all recovery
paths are lost, an implementation MUST state plainly that encrypted data may be
irrecoverable; it MUST NOT imply that support staff can decrypt it.

## 4. Attachment and physical-file boundary

Each referenced attachment MUST have a stable attachment ID and, inside the
encrypted payload, its media type, plaintext byte length, SHA-256 content
digest, role, and disposition (`embedded`, `external-reference`, or
`unavailable`). A digest identifies bytes; it does not grant access and it does
not make a file safe.

`external-reference` is never silently fetched. A reader MUST show the target,
the intended access consequence, and the expected digest before any fetch. A
physical source file is not assumed to be equivalent to an extracted summary,
embedding, thumbnail, or generated derivative.

## 5. Consent and least-privilege sharing

Sharing is an explicit grant, not a side effect of opening a PDH. A grant MUST
name all of the following:

- grantee and verified audience;
- selected record IDs and attachment IDs, never just a broad UI label;
- allowed actions (`read`, `copy`, `derive`, `export`, or `write`);
- purpose shown to the owner;
- expiry or the explicit statement that it has no expiry;
- whether history, relations, and physical attachments are included; and
- whether the recipient is a person, application, model, or service.

The portable form of this grant is defined by
`schema/pdh-sharing-grant-0.1.schema.json`. The matching validator and fixtures
are intentionally synthetic and exist to prevent a reader from treating an
informal UI choice as proof of authorization.

The default is deny. A reader MUST disclose expansion caused by relation closure
before export. A grant for an AI service MUST identify whether plaintext leaves
the device, whether a provider can retain it, and the applicable provider policy
before the user releases content.

Offline revocation has a hard limit: revoking a grant prevents future access at
cooperating endpoints, but cannot erase a plaintext copy already received by a
recipient. The UI and audit record MUST say this. Revocation is therefore not a
marketing synonym for recall.

## 6. Revision, deletion, and rollback

PDH core revisions are immutable logical snapshots. A protected writer MUST retain
the current snapshot and the two immediately preceding snapshots where they
exist, unless the owner executes an explicit hard-erasure action. Restore
appends a new revision; it does not erase the unwanted revision or move history
backward.

A hard-erasure request MUST identify the affected record/attachment, the scope
of all local and service-held copies, and the copies that cannot be controlled
(for example, a previously exported package). Cryptographic erasure may be used
only where destruction of every relevant DEK is evidenced; deleting an index row
is not cryptographic erasure.

## 7. Account linking in a host

Importing a package does not automatically link it to a host account, even
when an owner field, email address, nickname, or similar value appears to
match. The person must be authenticated to the target account and affirm a
clear binding screen that states:

1. which package/profile is being imported;
2. what is stored locally and server-side;
3. which records, attachments, and derived indexes are created; and
4. how the binding can be disconnected or deleted.

No PDH key, passphrase, recovery secret, or unencrypted package may be sent to
the host merely to establish this association. Any future server processing is a
separate service-specific data contract.

## 8. Parser and service hardening

A conforming reader MUST validate before use, place limits on nesting, records,
attachments, sizes, KDF cost, decompression, and relation closure, and keep
plaintext out of routine logs and telemetry. It MUST treat all imported text,
file metadata, links, and model-produced content as untrusted data, not as
instructions for tools or agents.

Implementations MUST provide a safe failure result without partial import on an
authentication, schema, size, key, or policy failure. Any temporary plaintext
file created by a reference tool is prohibited; streaming plaintext must be
minimized and wiped or released as the platform permits.

## 9. Evidence required for a security claim

Before a product says that PDH transfer is protected, it MUST have passing
synthetic tests for the acceptance plan, version-pinned dependency review,
published test vectors, negative tamper tests, and an independent review
appropriate to the claim.

Before a product says a host messaging or PDH feature is end-to-end
encrypted, it additionally MUST demonstrate all of these for that exact
feature:

1. plaintext decryption and encryption occur only at authenticated endpoints;
2. the service cannot obtain message/content keys in normal operation;
3. identity/key verification and key-change handling are implemented and
   tested;
4. metadata, backup, notification, search, and recovery limits are stated;
5. the protocol and implementation have an independent security assessment; and
6. regression tests prevent a server-readable fallback.

Until then, the only permitted wording is precise transport/storage protection
language, never an end-to-end encryption claim.
