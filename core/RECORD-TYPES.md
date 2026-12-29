# Initial PDH record type registry

Status: local review draft for PDH core. The initial stable type tree and scope
notes are defined in `TAXONOMY-AND-RELATIONS.md`. The contracts below define
minimum interoperable values for the first implemented types; they are not
user-interface screens and not complete domain applications.

Unless a type says otherwise, each structured value is carried in a content block with media type
`application/json`. Fields not defined here belong in a URI-named extension,
not as undocumented properties in the core value.

## 1. Knowledge

Type: `urn:pdh:record-type:knowledge-note`

Minimum value:

```json
{
  "body": "A user-owned explanation or observation.",
  "body_media_type": "text/markdown"
}
```

Optional values may include `concepts` as an array of strings and `valid_at` as
an RFC 3339 timestamp. A derived summary must be a separate derived record linked
to its source; it must not silently replace the user's original note.

## 2. Project

Type: `urn:pdh:record-type:project`

Minimum value:

```json
{
  "status": "active",
  "summary": "A synthetic project description."
}
```

Portable status values are `planned`, `active`, `paused`, `completed`, and
`cancelled`. Product-specific workflows belong in extensions. Tasks link to a
project with the relation `urn:pdh:relation:belongs-to`.

## 3. Task

Type: `urn:pdh:record-type:task`

Minimum value:

```json
{
  "status": "open",
  "summary": "A synthetic action."
}
```

Portable status values are `open`, `in-progress`, `blocked`, `completed`, and
`cancelled`. Optional `due_at` uses RFC 3339. Dependencies use
`urn:pdh:relation:depends-on`; the task value does not duplicate another record.

## 4. Finance

Type: `urn:pdh:record-type:financial-entry`

Minimum value:

```json
{
  "amount": "125.50",
  "currency": "EUR",
  "direction": "expense",
  "occurred_at": "2026-11-12T10:00:00Z"
}
```

`amount` is a decimal string, never a binary floating-point number. `currency`
uses an uppercase ISO 4217 code when one exists. Portable direction values are
`income`, `expense`, `asset`, `liability`, and `transfer`. An entry is personal
data, not proof of payment or a legally sufficient accounting record.

## 5. Reminder

Type: `urn:pdh:record-type:reminder`

Minimum value:

```json
{
  "message": "A synthetic reminder.",
  "trigger_at": "2026-11-20T09:00:00+03:00"
}
```

A reminder must have either `trigger_at` or a documented recurrence extension.
The timestamp includes its UTC offset. A named time zone may be carried in an
extension using an IANA Time Zone Database identifier. Import does not authorize
notification delivery; the receiving application asks the user separately.

## 6. Concept

Type: `urn:pdh:record-type:concept`

Minimum value:

```json
{
  "notation": "career.employment",
  "scheme_uri": "urn:pdh:concept-scheme:initial:0.1",
  "preferred_labels": {"en": "Employment"}
}
```

`notation` is stable within its concept scheme. Labels are editable and
multilingual. Changing a label does not change the concept. A material change
of meaning requires a new concept record and notation. Hierarchy and associative
links use the SKOS predicates registered in `TAXONOMY-AND-RELATIONS.md`.

## 7. Area

Type: `urn:pdh:record-type:area`

Minimum value:

```json
{
  "summary": "An ongoing responsibility without a planned completion date."
}
```

An area differs from a project because it is maintained rather than completed.
Items link to it with `urn:pdh:relation:belongs-to-area`.

## 8. Resource collection

Type: `urn:pdh:record-type:resource-collection`

Minimum value:

```json
{
  "summary": "A topic-oriented collection of reusable material."
}
```

Items link to it with `urn:pdh:relation:resource-for`. A resource collection is
an organizational context; it does not replace the semantic type of its items.

## 9. Work procedure

Type: `urn:pdh:record-type:work-procedure`

A work procedure carries at least one non-empty text or structured content block
that describes how to perform a work activity. It may link to an area, a project,
a resource collection, concepts, sources, and physical attachments. It must not
contain account passwords, access tokens, or private keys.

## Cross-domain rules

1. The package record ID is the identity; `title` is a user-editable caption,
   and titles and names are not identifiers.
2. A record type URI is stable for the lifetime of the record. A material change
   of meaning creates a new record and may use `urn:pdh:relation:supersedes`.
3. Every successful change creates a new immutable revision. A writable hub
   keeps at least the current and two immediate prior revisions when they exist.
4. Restore creates a new revision and never erases the mistaken revision.
5. Relations connect records instead of copying whole records into each other.
6. Original user content and derived AI content remain separate records with
   provenance and an explicit derivation relation.
7. Search chunks and embeddings are derived indexes, not canonical records.
8. A package's content never grants permission to publish, train, notify, pay,
   contact, or fetch external resources.

## Referenced registries

- [ISO 4217 currency list maintenance agency](https://www.six-group.com/en/products-services/financial-information/data-standards.html)
- [IANA Time Zone Database](https://www.iana.org/time-zones)
