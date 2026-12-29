# PDH initial structure and governing rules

Status: consolidated local review draft for PDH core. This document is the shortest
complete view of the initial logical model. Detailed normative package rules are
in `SPECIFICATION.md`; type scopes and relation details are in
`TAXONOMY-AND-RELATIONS.md` and `RECORD-TYPES.md`.

## 1. Complete initial structure

```text
PDH hub
|
|-- A. Stable semantic graph
|   |-- D01 Identity and preferences
|   |   |-- personal-profile
|   |   |-- preference
|   |   |-- identifier-reference
|   |   `-- account-reference
|   |-- D02 People and relationships
|   |   |-- person
|   |   |-- organization
|   |   |-- group
|   |   |-- relationship
|   |   |-- contact-point
|   |   `-- interaction
|   |-- D03 Work and career
|   |   |-- employment
|   |   |-- professional-role
|   |   |-- responsibility
|   |   |-- skill
|   |   |-- credential
|   |   |-- work-agreement
|   |   |-- work-procedure
|   |   |-- achievement
|   |   |-- portfolio-item
|   |   `-- career-goal
|   |-- D04 Knowledge and learning
|   |   |-- knowledge-note
|   |   |-- concept
|   |   |-- source
|   |   |-- resource-collection
|   |   |-- learning-program
|   |   |-- lesson
|   |   |-- research-item
|   |   |-- method
|   |   |-- question
|   |   `-- answer
|   |-- D05 Projects and goals
|   |   |-- project
|   |   |-- area
|   |   |-- goal
|   |   |-- milestone
|   |   |-- deliverable
|   |   |-- decision
|   |   `-- risk
|   |-- D06 Tasks and routines
|   |   |-- task
|   |   |-- checklist
|   |   |-- routine
|   |   |-- habit
|   |   `-- shopping-list
|   |-- D07 Time and reminders
|   |   |-- event
|   |   |-- meeting
|   |   |-- appointment
|   |   |-- reminder
|   |   |-- deadline
|   |   `-- schedule
|   |-- D08 Finance and legal
|   |   |-- financial-entry
|   |   |-- financial-account
|   |   |-- budget
|   |   |-- invoice
|   |   |-- bill
|   |   |-- debt
|   |   |-- financial-asset
|   |   |-- insurance-policy
|   |   `-- legal-record
|   |-- D09 Health and wellbeing
|   |   |-- health-condition
|   |   |-- health-measurement
|   |   |-- medication
|   |   |-- treatment
|   |   |-- health-activity
|   |   |-- meal
|   |   `-- mood-observation
|   |-- D10 Home, possessions, and consumption
|   |   |-- residence
|   |   |-- physical-item
|   |   |-- vehicle
|   |   |-- inventory
|   |   |-- purchase
|   |   |-- warranty
|   |   `-- maintenance-record
|   |-- D11 Places and travel
|   |   |-- place
|   |   |-- trip
|   |   |-- itinerary
|   |   |-- reservation
|   |   `-- route
|   |-- D12 Communication, media, and digital assets
|   |   |-- conversation
|   |   |-- message
|   |   |-- document
|   |   |-- image
|   |   |-- audio
|   |   |-- video
|   |   |-- dataset
|   |   `-- software-reference
|   `-- D13 Reflection and life history
|       |-- journal-entry
|       |-- memory
|       |-- experience
|       `-- personal-evaluation
|
|-- B. Record identity and current snapshot
|   |-- id: stable UUID for the item
|   |-- type: stable semantic URI
|   |-- title: user-editable caption
|   |-- revision_id and monotonic revision number
|   |-- parent_revision_id and change_kind
|   |-- active, archived, or deleted lifecycle state
|   |-- timestamps and optional language
|   |-- ordered content blocks
|   |-- typed relations
|   |-- attachment references
|   |-- provenance
|   `-- URI-named extensions
|
|-- C. Immutable revision ledger
|   |-- current snapshot in records
|   |-- prior snapshots in record_revisions
|   |-- minimum fallback window: current plus two immediate priors
|   |-- restore creates a new revision
|   |-- optimistic conflict check with expected_revision
|   `-- explicit hard erasure overrides retention when required
|
|-- D. Organizational and actionability views
|   |-- Projects: finite outcomes
|   |-- Areas: ongoing responsibilities
|   |-- Resources: topic-oriented collections
|   |-- Archive: archived lifecycle state
|   `-- Inbox: optional application view, not a semantic type
|
|-- E. Physical and digital objects
|   |-- record describes the object and its meaning
|   |-- attachment descriptor carries media type, size, and SHA-256
|   |-- embedded member for self-contained transfer
|   `-- external locator resolved only after separate authorization
|
|-- F. Portable .pdh selection
|   |-- self-contained, excerpt, or references-only profile
|   |-- current-only history for a light export
|   |-- include-history with numeric depth
|   |-- include-history through revision 1
|   |-- complete or explicitly partial closure
|   `-- selected root records and explicit omissions
|
`-- G. Replaceable derived services
    |-- search indexes
    |-- chunks and overlap policy
    |-- embeddings and vector indexes
    |-- summaries and model outputs
    |-- MCP or another agent adapter
    `-- product-specific user interface and automation
```

## 2. Canonical tree and Decision Maker routing

The semantic tree is a pre-established portable structure, not a folder tree
invented from each user's captions. Domain and record-type URIs define the
interoperable meaning. A user may rename or localize the visible captions of a
trunk, branch, leaf, record, or view, but captions MUST NOT redefine a semantic
location. Removing a person's data empties the relevant location or creates the
appropriate tombstone and history; it does not remove or reinterpret the
portable semantic type.

A hub may contain any number of records and may distribute them across multiple
local files, encrypted archives, or compatible stores. Storage distribution does
not alter canonical identity. Importers map an incoming `.pdh` selection by its
stable types, identifiers, revisions, and relations, never by caption alone.

A Decision Maker is the operational role that routes a request to candidate
semantic locations and one of four operations: answer, enrich, import, or
export. It MUST preserve the canonical tree and MUST NOT create a replacement
taxonomy from an inference. The protocol does not mandate an LLM, embedding,
similarity method, or vendor for this role. A host making language-independent
answer claims is responsible for using models that support the languages it
claims. Decision routing never grants access or replaces explicit owner consent.

1. **Answer** retrieves relevant canonical knowledge for a response.
2. **Enrich** adds, updates, deletes, or history-preservingly changes
   owner-authorized knowledge at a semantic location.
3. **Import** validates and maps an incoming `.pdh` selection, including
   chronology and revisions, before merge or addition.
4. **Export** creates an owner-selected `.pdh` selection for move, sharing,
   verified source deletion, or offline retention.

## 3. Identity, captions, and meaning

1. `id` identifies one item and MUST remain stable.
2. `type` identifies the item's semantic kind and MUST remain stable for that ID.
3. `title` is the user's display caption and MAY change in any revision.
4. Renaming a caption does not change meaning, identity, relations, or provenance.
5. A material change of meaning creates a new record ID and the correct type. It
   MAY link to the prior item with `urn:pdh:relation:supersedes`.
6. A type URI or concept notation MUST never be reused for a different meaning.
7. An importer MUST compare an incoming snapshot with the stored record and
   reject a changed type or creation timestamp.

## 4. Revision and fallback rules

1. A successful mutation MUST append a new immutable snapshot. It MUST NOT
   overwrite a prior snapshot in place.
2. Every snapshot has a globally unique `revision_id`, a positive monotonic
   `revision`, a `change_kind`, and, after revision 1, the immediate
   `parent_revision_id`.
3. A conforming writable hub MUST retain the current snapshot and at least the
   two immediate prior snapshots when they exist. It MAY retain more or all.
4. The fallback minimum applies independently to caption, content, structured
   details, relations, attachment references, state, and provenance changes.
5. The immediate two prior snapshots MUST be directly restorable full logical
   snapshots. Deltas MAY be a derived storage optimization but MUST NOT be the
   only recovery source for the minimum fallback window.
6. Restore never moves the current pointer backwards and never deletes the
   mistaken revision. It creates a new revision whose parent is the latest
   revision, while `restored_from_revision_id` and `restored_from_revision`
   identify the selected older snapshot.
7. A mutation request MUST carry the revision it read as `expected_revision`.
   If the stored current revision differs, the service MUST return a conflict
   and MUST NOT silently overwrite either version.
8. Revisions for one record MUST keep the same record ID, type, and creation
   timestamp. Revision numbers and parent links MUST form an immediate chain.
9. A deleted tombstone cannot be silently revived under the same ID. Explicit
   recovery after deletion creates a new record and may link to the tombstone.
10. Explicit user-requested hard erasure and a binding legal deletion rule
    override fallback retention. The implementation removes retained snapshots
    and unreferenced attachment bytes according to its deletion contract; it
    MUST NOT claim that erased content remains recoverable.
11. Cryptographic tamper evidence, signatures, and encrypted history storage
    remain the PDH security contract requirements. Logical revision validation alone is not a
    security or non-repudiation claim.

## 5. Storage efficiency rules

1. Small logical records use full snapshots for predictable and fast restore.
2. Attachments are content-addressed by digest. Unchanged bytes are referenced
   by several revisions rather than copied several times.
3. A changed physical file receives a new descriptor and digest. An old blob is
   retained while any retained revision still references it.
4. Garbage collection may remove a blob only when no current or retained
   revision references it and no other retention rule protects it.
5. Derived chunks, embeddings, thumbnails, and search indexes are rebuildable
   and are not revision authority.

## 6. PARA and semantic-tree rules

1. The semantic tree answers **what the item is**. PARA answers **where it is
   actionable now**. The two layers MUST remain independent.
2. Items link to projects with `supports-project`, areas with `belongs-to-area`,
   and resource collections with `resource-for`.
3. One item may link to several projects, areas, resources, and concepts without
   duplication.
4. Archive is `state: archived`, not a type or copied folder. Archiving preserves
   semantic identity, content, provenance, and relations.
5. A to-do list is a `checklist`; each independently trackable entry is a `task`
   related with `part-of`. Dynamic views such as Today or Overdue are queries,
   not copied lists.

## 7. Relationship rules

1. Relations are directed typed assertions with exactly one internal record
   target or external URI target.
2. Missing selected internal targets are invalid. An intentional omission uses
   an external URI and a partial-closure declaration.
3. Duplicate assertions, prohibited self-relations, and cycles in hierarchy,
   containment, dependency, and supersession are invalid.
4. SKOS `broader` is an immediate concept hierarchy and `related` is symmetric
   and non-transitive. The same pair cannot be both directly or transitively
   hierarchical and related.
5. A connection with its own content, dates, status, or provenance is a record,
   not an overloaded inline relation.
6. A relation does not grant permission to read, publish, contact, train, pay,
   notify, execute, or fetch an external object.

## 8. Package and history-selection rules

1. `current-only` carries no prior snapshots and is suitable for a light export.
2. `include-history` carries prior snapshots in `record_revisions`.
3. A numeric history `depth` requests that many immediate prior revisions per
   selected current record; `all` requests the complete chain through revision 1.
4. `closure: complete` MUST contain the required immediate chain. A missing
   revision is a validation failure.
5. `closure: partial` explicitly permits selected omissions and SHOULD declare
   `omitted_revision_count` when known.
6. A current-only export does not prove that the source hub violated its local
   minimum retention rule; it only omits history from that transfer.
7. Historical attachment references require descriptors in the package. The
   chosen package profile still decides whether bytes are embedded or external.

## 9. Provenance, AI, and authorization boundaries

1. User-authored, imported, and derived content remain distinguishable.
2. AI-derived content is a separate revision or record with explicit provenance;
   it never silently replaces the user's source.
3. Chunks, embeddings, prompts, and model-specific indexes are replaceable
   derivatives and MUST NOT become the only copy of user knowledge.
4. MCP is an adapter for operations, not the storage format or source of truth.
5. A package is data, not authorization. Import remains private by default and
   requires separate user actions for publication, training, contact, payment,
   notifications, execution, or network retrieval.

## 10. Initial conformance boundary

A conforming draft implementation validates schema, identifiers, current and
historical revision chains, the requested fallback window, timestamps, relations,
attachment descriptors, credential-free external locators, owner-confirmed
ingestion links, embedded blob size and digest, and unsupported versions.
It reports schema, semantic, blob, conflict, and history failures distinctly.

Encryption, password and key derivation, recovery, signatures, encrypted archive
layout, metadata exposure, safe extraction, and secure deletion evidence belong
to the PDH security contract. Passing this logical draft does not authorize use with real personal
data and does not prove security.

## 11. Normative and design references

- [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12)
- [IETF RFC 9562: UUIDs](https://www.rfc-editor.org/rfc/rfc9562)
- [IETF RFC 3339: timestamps](https://www.rfc-editor.org/rfc/rfc3339)
- [W3C SKOS Reference](https://www.w3.org/TR/skos-reference/)
- [W3C PROV-O](https://www.w3.org/TR/prov-o/)
- [The PARA Method by Tiago Forte](https://fortelabs.com/blog/para/)
