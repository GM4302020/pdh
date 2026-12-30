# Interoperability with Portable Memory (`.mem`)

Status: informative draft mapping between PDH Portable Data `0.1.0-draft.3` and
[Portable Memory](https://github.com/MacPaw/portable-memory) format `1.2`. It is
not normative for either format and no converter ships yet. Corrections are
welcome in a Discussion or a "Specification change" issue.

## Why both

Portable Memory defines typed AI-memory kinds (episodes, entities, edges, facts,
preferences), bi-temporal supersession, tombstones with proof of reach, and
signed manifests, and deliberately leaves encryption to an outer envelope. PDH
adds an authenticated encryption envelope, a per-record immutable revision chain
with `expected_revision` conflict detection, declared partial export, and a
consent and sharing-grant model. The goal is that a `.mem` bundle can travel
inside a PDH package, and a PDH selection can be offered to a `.mem` consumer,
with every loss stated.

## `.mem` to PDH (import)

| `.mem` | PDH | Notes |
|---|---|---|
| `entity` with `type` person | record `urn:pdh:record-type:person` | `canonicalName` → `title`; `summary` → `text/plain` content |
| `entity` with `type` organization | `urn:pdh:record-type:organization` | |
| `entity` with `type` place or location | `urn:pdh:record-type:place` | |
| other `entity` | `urn:pdh:record-type:concept` | original `type` and `aliases` kept in the extension |
| `episode` | `urn:pdh:record-type:memory` | `summary` → `title`; `details` → content; `eventTime` → extension; `deletedAt` set → tombstone |
| `fact` | `urn:pdh:record-type:knowledge-note` | `text` → `text/plain` block; `subject`, `predicate`, `object` → an `application/json` block; `episodeID` → relation `urn:pdh:relation:derived-from` |
| `preference` | `urn:pdh:record-type:preference` | natural key `key` kept in the extension |
| `procedure` | `urn:pdh:record-type:method` | |
| `edge` | relation on the source entity record | predicate `urn:portable-memory:edge-type:<edgeType>` (a URI); confidence and evidence ids in the extension |
| `factLink`, `episodeLink` | relations `urn:pdh:relation:references` | `linkType` kept in the extension |
| bi-temporal supersession (`tValidTo`, `supersededBy`) | successor record with relation `urn:pdh:relation:supersedes` | PDH treats a material change of meaning as a new record (Structure and Rules §3) |
| `resource` (`contentHash`, `uri`) | external attachment descriptor | `uri` → `locator` (never with credentials); `contentHash` → `sha256` when it is SHA-256 |
| `chunk` and `embeddings/*.vec` | derived layer, only inside the encrypted payload | reused only when the embedding profile matches exactly, otherwise rebuilt from text |
| `audit/tombstones.jsonl` | tombstone records (`state: deleted`, no title, no content) | `op: redact` is also a tombstone; `derived` ids kept in the extension |
| `claimClass` | `provenance.source_type` | `asserted` → `user-authored`; `observed`, `imported` → `imported`; `inferred`, `merged` → `derived` |
| `assertedBy`, `mergedFrom`, `confidence`, `importance` | record extension `urn:pdh:extension:portable-memory` | kept verbatim |
| unknown vendor kinds and `ext` remainders | extension `urn:pdh:extension:portable-memory:raw` | carried byte for byte, never interpreted |
| `secretRef` | not imported | PDH never carries secret values; Portable Memory never exports them either |

Each imported record starts at revision 1 with `change_kind: create`, because
`.mem` has no per-record revision chain.

## PDH to `.mem` (export)

| PDH | `.mem` | Loss |
|---|---|---|
| `person`, `organization`, `place`, `concept` records | `entity` | captions only; structured content stays in `ext` |
| `memory`, `knowledge-note`, and other content records | `episode` (`summary` = title, `details` = text) | record type kept in `ext` |
| relations between entity-like records | `edge` | relations to other kinds become `episodeLink` |
| `supersedes` relations | `tValidTo` and `supersededBy` on the earlier row | |
| `record_revisions` (earlier snapshots) | not representable | **history is lost**; only current snapshots and supersession travel |
| tombstones | `audit/tombstones.jsonl` (`op: delete`) | |
| external attachments | `resource` with `uri` and `contentHash` | embedded bytes are not carried |
| sharing grants, consent, `expected_revision` | not representable | **consent boundaries are lost**; a `.mem` export is therefore only for the owner |
| encryption | none; the bundle is plaintext | export to `.mem` only on the owner's explicit request, or keep the bundle inside a `pdh-secure-1` envelope |

## Open questions

1. A registered `edgeType` vocabulary would allow mapping to PDH core relation
   predicates instead of a namespaced URI.
2. Episode timestamps (`eventTime`, `mentionTime`, `ingestionTime`) have no
   direct PDH field; a small PDH extension could standardize them.
3. Portable Memory's visibility proposal (scopes) could map to PDH sharing
   grants once it becomes normative.
