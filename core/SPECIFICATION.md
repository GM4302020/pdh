# PDH Portable Data 0.1.0-draft.3

Status: local review draft for PDH core. This document is not a published standard
and must not be used with real personal data.

Normative terms such as MUST, MUST NOT, SHOULD, and MAY are used as requirement
keywords in this draft.

## 1. Purpose and scope

PDH Portable Data defines a vendor-neutral logical package for moving a selected
part of a person's data between compatible tools. A package may carry one record,
many records, or a selected graph from a much larger hub. The specification does
not assume a particular database, model, agent, vector store, MCP server, cloud,
or user interface.

This draft defines package and record identity, typed multilingual content,
provenance and relations, immutable revision history, attachment descriptors,
partial export semantics, extension rules, validation layers, and the PDH1
migration boundary.

This draft does not define encryption, access authorization, model training,
retrieval ranking, archive compression, or a public network protocol.

## 2. Conformance units

A conforming producer MUST emit a manifest accepted by the JSON Schema and the
semantic rules in this specification. A conforming consumer MUST validate before import,
MUST treat imported data as private by default, and MUST NOT interpret a package
as permission to train, publish, contact third parties, or make external requests.

An implementation MAY impose documented resource limits. Such limits are local
implementation policy and MUST NOT be encoded as a universal record-count limit.
The core schema therefore has no 10,000- or 27,000-record ceiling.

## 3. Package profiles

`self-contained` carries every listed attachment as a package member. It is
appropriate for offline transfer.

`excerpt` carries a selected graph. It may contain embedded attachments, external
references, and explicit omissions. A consumer MUST preserve the distinction
between an omitted relation and a relation that never existed.

`references-only` carries records and attachment metadata but no attachment
bytes. Resolving a locator is a separate user-authorized action. A consumer MUST
NOT fetch locators during validation.

`history.mode` is `current-only` when the package intentionally carries no prior
snapshots. It is `include-history` when `record_revisions` carries prior
snapshots. An include-history package declares a positive numeric depth or `all`,
and declares whether that requested history closure is complete or partial.

## 4. Identity and selection

`package_id` identifies one export event and MUST NOT be reused for a rewritten
package. Record and attachment IDs MUST be UUIDs and MUST be globally unique
within the package.

`selection.scope` is `all` only when the exporter states that the package includes
all records in the selected PDH scope. Otherwise it is `selected`.

`selection.root_record_ids` names the records explicitly selected by the user or
export policy. Every root ID MUST exist in `records`.

`selection.closure` is `complete` only when all relations required by the export
policy are represented. It is `partial` when related records were intentionally
omitted. `omitted_record_count` SHOULD be supplied when known.

## 5. Records and content

Each record has an immutable `id`, a positive monotonic `revision`, a lifecycle
`state`, and a URI-valued `type`. The type is immutable for that record ID. A
material change of meaning requires a new record ID and the correct type; the new
record may link to the old one with `urn:pdh:relation:supersedes`. Core PDH types may use
the `urn:pdh:record-type:` namespace. Independent extensions SHOULD use stable
URIs under a namespace controlled by their publisher.

`title`, when present, is the user's editable display caption. It is not an
identifier or type discriminator. Renaming a record MUST NOT change its ID, type,
provenance, content meaning, or relations.

An isolated package cannot prove that a previously stored record kept its type.
On update or merge, a consumer MUST compare the incoming record with the stored
record of the same ID and reject a changed type, changed `created_at`, a
non-increasing revision, or revival of a deleted tombstone. The reference
validator exposes this check as `validate_record_transition`.

### 5.1 Immutable revisions, fallback, and restore

Every successful mutation of a writable hub MUST append a new logical snapshot.
It MUST NOT overwrite its predecessor. Each snapshot has a unique `revision_id`,
a monotonic `revision`, a `change_kind`, and, after revision 1, the immediate
`parent_revision_id`.

A conforming writable hub MUST retain the current snapshot and at least the two
immediate prior snapshots when they exist. It MAY retain more. The minimum two
prior snapshots MUST be directly restorable full logical snapshots; deltas may
be an optimization but cannot be their only recovery representation.

A restore MUST append another revision. Its parent is the latest revision and
`restored_from_revision_id` identifies the selected older snapshot. Restore does
not delete the mistaken revision and does not move the current pointer backward.

Every mutation request MUST provide the revision it read as `expected_revision`.
A mismatch is a conflict: the service MUST preserve both states and MUST NOT
silently overwrite the newer revision. Conflict resolution produces a separately
identified merge revision or another explicit user-selected revision.

An explicit hard-erasure request or binding deletion rule overrides revision
retention. Erased snapshots and unreferenced bytes are removed under the
implementation's deletion contract. A deleted tombstone is not silently revived
under the same ID; an explicit recovery after deletion creates a new record.

In a package, the current snapshot is in `records` and prior snapshots are in
`record_revisions`. With complete numeric depth, every selected record carries
up to that many immediate predecessors. With depth `all`, the complete
predecessor chain through revision 1 is present. A partial history selection
declares omissions. A
current-only transfer does not prove that the source hub failed to retain local
fallback history; it only omits it from that transfer.

`content` is an ordered list of blocks. Each block declares a media type and a
JSON-compatible value. Plain text SHOULD use `text/plain`; formatted text SHOULD
use a documented media type such as `text/markdown`; domain structures SHOULD
use `application/json` and document their shape through the record type or an
extension schema.

An active record MUST contain at least one content block. An archived record also
retains its content and has `archived_at`; archive changes actionability, not
semantic identity. A deleted record is a
tombstone: it MUST contain no title, content, or attachment references. Tombstones
allow a delta or merge to preserve an intentional deletion instead of reviving an
older copy. A package does not define conflict resolution; the importing user or
system must apply a separately documented merge policy.

`language`, when present, uses a BCP 47 language tag. Language describes content;
it is not an identity attribute and MUST NOT be required for addressing a person.

The initial type tree covers identity, people, career, knowledge, projects,
tasks, time, finance and legal matters, health, home and possessions, travel,
communications and media, and reflection. Its stable URIs and scope notes are in
`TAXONOMY-AND-RELATIONS.md`. Domain value contracts remain separately versioned
so the portable core can evolve without binding every implementation to one
product.

## 6. Relations

A relation has a URI-valued `predicate` and exactly one target: `record_id` for a
record carried in the package, or `external_uri` for a target not carried in it.
Every internal target MUST exist. A partial export MUST use an external URI,
rather than a missing internal ID, when it intentionally omits the target.

Duplicate relations in one record are invalid. Hierarchical, containment,
dependency, and supersession predicates MUST NOT point to the source record and
MUST be acyclic when all targets are internal. Core predicates with constrained
targets MUST satisfy the target types in `TAXONOMY-AND-RELATIONS.md`.

An inline relation is a simple assertion. When a connection needs its own dates,
status, content, provenance, or lifecycle, it MUST be a record that links its
participants. A relation never grants authorization.

### 6.1 Concepts and labels

Portable concept records use `urn:pdh:record-type:concept`. Their UUID and
notation carry identity; preferred and alternate labels are editable and may be
multilingual. The initial model uses SKOS `broader` for direct hierarchy and SKOS
`related` for associative links. A hierarchy MUST be acyclic, and the same pair
MUST NOT be both hierarchical and related.

### 6.2 PARA organization

PARA is an actionability view, not the semantic tree. Projects use project
records, areas use area records, and resources use resource-collection records.
Other items connect to those contexts through typed relations and may connect to
more than one of each. Archive is the core `archived` lifecycle state, not a
record type or a copied folder. An Inbox may be an application view but is not a
portable semantic type.

## 7. Attachments and physical files

Attachment descriptors separate knowledge about a file from the bytes of the
file. Every descriptor includes media type, exact byte length, and lowercase
SHA-256 digest.

Several revisions may reference one unchanged attachment descriptor and blob.
A changed physical file receives another descriptor and digest. Garbage
collection MUST NOT remove bytes while a current or retained revision references
them.

An `embedded` descriptor has a relative `member_path` below `attachments/` and no
locator. A validator with package-member access MUST verify presence, byte length,
and digest before reporting blob conformance.

An `external` descriptor has a URI locator and no member path. The locator may be
unavailable, private, temporary, or unsafe. Validation checks only its syntax and
MUST NOT access it. Importers MUST request separate user authorization before any
network retrieval and SHOULD warn that a locator can disclose network metadata.

The model supports both original physical files and derived knowledge. A user may
export either or both. A derived description MUST NOT be presented as the original
file.

### 7.1 Required physical-location registration

Every physical file carried by PDH has one portable storage registration in its
attachment descriptor. `disposition: embedded` with `member_path` identifies the
file inside the `.pdh` package. `disposition: external` with `locator` identifies
an owner-managed external location. These fields are required by the schema and
travel with the attachment descriptor; a consumer MUST preserve them and MUST
NOT dereference an external locator during validation or without separate owner
authorization. A host-specific filesystem path, cloud account identifier, or
credential is not a portable location and MUST NOT be required. A locator MUST
NOT carry a credential; a validator MUST reject a locator whose URI authority has
a userinfo component (RFC 3986 section 3.2.1). Detecting a secret carried in a
query string or a signed temporary URL is a metadata-exposure question reserved
for the PDH security contract.

### 7.2 File extraction and owner confirmation

A host may add capabilities such as speech transcription, image understanding,
PDF reading, QR recognition, receipt extraction, or video analysis. PDH does not
require any such capability. When an Agent or host creates canonical knowledge
from a physical attachment, however, the resulting record MUST carry an
`ingestion` object. It records the source attachment IDs, the chosen extraction
scope, and an owner confirmation with a confirmation timestamp. The source
attachment IDs MUST also be linked by that record's `attachment_ids`.

`extraction_scope` records what the owner chose to preserve: `metadata-only`,
`key-facts`, `summary`, `transcript`, `structured-extraction`, or `custom`. For
example, an owner may confirm only that a film was watched, or may separately
confirm its synopsis, cast, and other extracted facts. Unconfirmed model output
is a proposal, not PDH canonical knowledge, and MUST NOT be exported as a
confirmed extraction. The confirmed record, its provenance, the source attachment
descriptor, and the confirmation travel in a `.pdh` package together.

## 8. Provenance, privacy, and extensions

Every record states whether it was user-authored, imported, or derived and when
it was captured. Optional source URIs and digests preserve traceability, but a
producer SHOULD omit identifiers unnecessary for the user's export.

No package-level owner identifier is required. This avoids turning identity into
an unnecessary portability requirement. A receiving system associates an import
with an account only through a separate, explicit user action.

`extensions` contains URI-named values. Unknown extensions MUST be preserved by
a lossless relay when feasible and MUST NOT change core semantics. An extension
cannot weaken a core MUST or carry silent authorization.

## 9. AI and retrieval boundary

PDH canonical data does not require chunks, embeddings, vector indexes, prompts,
or one decision-making model. Those are replaceable derived indexes. A consumer
MAY create them locally and SHOULD be able to rebuild them from canonical records.
If derived retrieval data is exported, it MUST identify the source record digest,
model or algorithm version, and creation time through a versioned extension. A
consumer that does not recognize the extension may ignore it without losing the
user's canonical knowledge.

MCP or another tool protocol may expose PDH operations, but it is an adapter, not
the storage format. A `.pdh` package remains usable without MCP.

A Decision Maker is the operational role that routes a request to candidate
semantic locations and to one of four operations: answer, enrich, import, or
export. Its rules are in section 2 of `STRUCTURE-AND-RULES.md`: it MUST preserve
the canonical tree, MUST NOT create a replacement taxonomy from an inference, and
never grants access or replaces explicit owner consent. This draft mandates no
model, embedding, similarity method, or vendor for the role. Its interface
contract is later work (future PDH retrieval and agent interface work) and is not part of package conformance.

## 10. Validation layers

Validation has distinct results:

1. **Schema validation** checks JSON structure, required properties, formats, and
   profile-specific attachment shape.
2. **Semantic validation** checks duplicate IDs and relations, root IDs,
   attachment references, ingestion source attachments that are present and
   linked by the record, external locators without userinfo credentials,
   internal relation targets and constrained target types,
   record and archive timestamp ordering, immutable type and creation time across
   included revisions, parent chains, restore sources, requested fallback depth,
   and prohibited relation cycles.
3. **Blob validation** checks embedded member presence, exact length, and digest.
4. **Security validation** belongs to the PDH security contract and is not satisfied by the first
   three layers.

A validator MUST report the failed layer and MUST NOT call a package secure merely
because schema, semantic, and blob checks pass.

## 11. Versioning and compatibility

`format_version` follows semantic versioning after the first stable release. Until
then, draft identifiers are intentionally incompatible unless this specification
explicitly says otherwise.

A consumer MUST reject an unknown major version. It MAY accept a newer compatible
minor version only when it preserves unknown extensions and understands every
required core field. Migration MUST produce a report listing mapped, preserved,
omitted, and rejected fields.

The earlier `PDH1` prototype is an input format, not this draft's encrypted
container. Its compatibility boundary is defined in `MIGRATION-PDH1.md`.

The transition from `0.1.0-draft.2` to `0.1.0-draft.3` is intentionally
incompatible because history metadata and `record_revisions` became required.

Review baseline 1 of `0.1.0-draft.3` (29 Nov 2026) adds no field and changes no
data shape. It makes the existing prohibition on credentials in a locator
machine-checked and records the frozen file set in `REVIEW-BASELINE.json`.

## 12. Packaging boundary for the PDH security contract

The eventual `.pdh` byte container may wrap this logical manifest and embedded
members. the PDH security contract must decide authenticated encryption, key derivation, recovery,
signatures, archive limits, path traversal defenses, and safe extraction. No
choice in this document pre-approves a cryptographic design.

## 13. Standards references

- [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12)
- [IETF RFC 9562: UUIDs](https://www.rfc-editor.org/rfc/rfc9562)
- [IETF BCP 47: language tags](https://datatracker.ietf.org/doc/bcp47/)
- [IETF RFC 3339: Internet timestamps](https://www.rfc-editor.org/rfc/rfc3339)
- [IETF RFC 3986: URI generic syntax](https://www.rfc-editor.org/rfc/rfc3986)
- [IANA media type registry](https://www.iana.org/assignments/media-types)
- [W3C PROV-O provenance ontology](https://www.w3.org/TR/prov-o/)
- [W3C SKOS Reference](https://www.w3.org/TR/skos-reference/)
- [The PARA Method by Tiago Forte](https://fortelabs.com/blog/para/)
