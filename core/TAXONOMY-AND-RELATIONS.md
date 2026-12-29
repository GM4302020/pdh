# PDH initial taxonomy and relationship model

Status: local review draft for PDH core. This document defines the initial stable
semantic tree and the rules that keep meaning separate from captions, folders,
and application-specific navigation.

## 1. Four independent layers

PDH separates four things that conventional folder systems often mix:

1. **Semantic identity.** A record UUID identifies one item. Its URI-valued
   `type` states what kind of item it is. Both remain stable for the lifetime of
   that item.
2. **Display caption.** `title` is the user's editable caption. Renaming it does
   not change identity, type, provenance, relations, or portability.
3. **Revision history.** Every update appends an immutable snapshot. At least
   the current and two immediate prior revisions remain available when they
   exist; restore creates another revision instead of rewriting history.
4. **Organizational context.** Projects, areas, resources, archive state, user
   collections, and application views decide where an item is useful. They do
   not redefine what the item means.

If the meaning of an item changes, a producer MUST create a new record with a
new UUID and the correct type. The new record MAY link to the old record with
`urn:pdh:relation:supersedes`. Reusing an old UUID or type URI for a different
meaning is invalid.

Package validation checks one snapshot. An importer or merger MUST additionally
compare an incoming record with its stored predecessor and reject a type change,
changed creation timestamp, non-increasing revision, or revival of a tombstone.
It must also require the expected current revision before accepting a mutation,
so a stale device cannot silently overwrite a newer update.

The labels below are default English captions for people and interfaces. The
stable URIs and their scope notes carry the interoperable meaning. An interface
may localize a label, and a user may choose another caption, without changing
the URI.

## 2. Initial semantic tree

This is a navigation concept scheme, not a rule that every record has exactly
one parent. The domain URIs group portable types for discovery. The record-type
URIs identify actual records.

```text
PDH
|-- D01 Identity and preferences
|   |-- personal-profile
|   |-- preference
|   |-- identifier-reference
|   `-- account-reference
|-- D02 People and relationships
|   |-- person
|   |-- organization
|   |-- group
|   |-- relationship
|   |-- contact-point
|   `-- interaction
|-- D03 Work and career
|   |-- employment
|   |-- professional-role
|   |-- responsibility
|   |-- skill
|   |-- credential
|   |-- work-agreement
|   |-- work-procedure
|   |-- achievement
|   |-- portfolio-item
|   `-- career-goal
|-- D04 Knowledge and learning
|   |-- knowledge-note
|   |-- concept
|   |-- source
|   |-- resource-collection
|   |-- learning-program
|   |-- lesson
|   |-- research-item
|   |-- method
|   |-- question
|   `-- answer
|-- D05 Projects and goals
|   |-- project
|   |-- area
|   |-- goal
|   |-- milestone
|   |-- deliverable
|   |-- decision
|   `-- risk
|-- D06 Tasks and routines
|   |-- task
|   |-- checklist
|   |-- routine
|   |-- habit
|   `-- shopping-list
|-- D07 Time and reminders
|   |-- event
|   |-- meeting
|   |-- appointment
|   |-- reminder
|   |-- deadline
|   `-- schedule
|-- D08 Finance and legal
|   |-- financial-entry
|   |-- financial-account
|   |-- budget
|   |-- invoice
|   |-- bill
|   |-- debt
|   |-- financial-asset
|   |-- insurance-policy
|   `-- legal-record
|-- D09 Health and wellbeing
|   |-- health-condition
|   |-- health-measurement
|   |-- medication
|   |-- treatment
|   |-- health-activity
|   |-- meal
|   `-- mood-observation
|-- D10 Home, possessions, and consumption
|   |-- residence
|   |-- physical-item
|   |-- vehicle
|   |-- inventory
|   |-- purchase
|   |-- warranty
|   `-- maintenance-record
|-- D11 Places and travel
|   |-- place
|   |-- trip
|   |-- itinerary
|   |-- reservation
|   `-- route
|-- D12 Communication, media, and digital assets
|   |-- conversation
|   |-- message
|   |-- document
|   |-- image
|   |-- audio
|   |-- video
|   |-- dataset
|   `-- software-reference
`-- D13 Reflection and life history
    |-- journal-entry
    |-- memory
    |-- experience
    `-- personal-evaluation
```

### D01 Identity and preferences

Domain URI: `urn:pdh:domain:identity`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:personal-profile` | User-owned descriptive profile facts. It is not an authentication account. |
| `urn:pdh:record-type:preference` | A stated choice, taste, or interaction preference. |
| `urn:pdh:record-type:identifier-reference` | A reference to an identifier and its issuing context. |
| `urn:pdh:record-type:account-reference` | A non-secret reference to an external account. Passwords, tokens, and private keys are forbidden. |

### D02 People and relationships

Domain URI: `urn:pdh:domain:people`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:person` | A person known to the user. It does not assert a verified legal identity. |
| `urn:pdh:record-type:organization` | A business, institution, community, or other organization. |
| `urn:pdh:record-type:group` | A user-meaningful set of people or organizations. |
| `urn:pdh:record-type:relationship` | A relationship whose role, period, or provenance deserves its own record. |
| `urn:pdh:record-type:contact-point` | A phone, email, address, handle, or comparable contact channel. |
| `urn:pdh:record-type:interaction` | A bounded interaction such as a call, visit, or exchange summary. |

### D03 Work and career

Domain URI: `urn:pdh:domain:career`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:employment` | A period of employment or independent professional engagement. |
| `urn:pdh:record-type:professional-role` | A role held in an employment, project, or organization. |
| `urn:pdh:record-type:responsibility` | An ongoing duty or accountable outcome. |
| `urn:pdh:record-type:skill` | A capability the user has, is developing, or is assessing. |
| `urn:pdh:record-type:credential` | A degree, certificate, license, or attested qualification. |
| `urn:pdh:record-type:work-agreement` | A contract, offer, policy acceptance, or other work agreement. |
| `urn:pdh:record-type:work-procedure` | Instructions for performing a work activity. |
| `urn:pdh:record-type:achievement` | A completed professional result or recognition. |
| `urn:pdh:record-type:portfolio-item` | Evidence or presentation of work selected for a portfolio. |
| `urn:pdh:record-type:career-goal` | A desired professional outcome, separate from its projects and tasks. |

### D04 Knowledge and learning

Domain URI: `urn:pdh:domain:knowledge`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:knowledge-note` | A user-owned explanation, observation, or note. |
| `urn:pdh:record-type:concept` | A stable concept in a concept scheme, with editable multilingual labels. |
| `urn:pdh:record-type:source` | A citable source or source description. |
| `urn:pdh:record-type:resource-collection` | A topic-oriented PARA resource context. |
| `urn:pdh:record-type:learning-program` | A course, curriculum, or bounded learning program. |
| `urn:pdh:record-type:lesson` | One learning unit or lesson. |
| `urn:pdh:record-type:research-item` | A research question, observation set, analysis, or finding treated as one item. |
| `urn:pdh:record-type:method` | A reusable method independent of one workplace or project. |
| `urn:pdh:record-type:question` | A question retained as a first-class item. |
| `urn:pdh:record-type:answer` | An answer linked to its question and sources. |

### D05 Projects and goals

Domain URI: `urn:pdh:domain:projects`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:project` | A finite effort with a concrete outcome and timeframe. |
| `urn:pdh:record-type:area` | An ongoing responsibility without a planned completion date. |
| `urn:pdh:record-type:goal` | A desired measurable outcome. |
| `urn:pdh:record-type:milestone` | A significant checkpoint in a project or goal. |
| `urn:pdh:record-type:deliverable` | An expected or produced project output. |
| `urn:pdh:record-type:decision` | A decision, its context, and its recorded rationale. |
| `urn:pdh:record-type:risk` | An uncertain condition that may affect an outcome. |

### D06 Tasks and routines

Domain URI: `urn:pdh:domain:tasks`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:task` | One actionable unit of work. |
| `urn:pdh:record-type:checklist` | An ordered or unordered reusable set of checks. |
| `urn:pdh:record-type:routine` | A repeatable procedure or sequence. |
| `urn:pdh:record-type:habit` | A behavior the user intends to repeat and observe over time. |
| `urn:pdh:record-type:shopping-list` | A purchase-oriented list, not a proof of purchase. |

### D07 Time and reminders

Domain URI: `urn:pdh:domain:time`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:event` | A bounded occurrence with time information. |
| `urn:pdh:record-type:meeting` | A planned or completed meeting with participants or agenda. |
| `urn:pdh:record-type:appointment` | A reserved time commitment. |
| `urn:pdh:record-type:reminder` | A request to bring another item or message to attention. |
| `urn:pdh:record-type:deadline` | A required or intended latest completion time. |
| `urn:pdh:record-type:schedule` | A timetable or recurrence definition. |

### D08 Finance and legal

Domain URI: `urn:pdh:domain:finance-legal`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:financial-entry` | A personal financial movement or position entry. |
| `urn:pdh:record-type:financial-account` | A user-described financial account or ledger context. |
| `urn:pdh:record-type:budget` | A spending or allocation plan for a period or purpose. |
| `urn:pdh:record-type:invoice` | A request for payment issued or received. |
| `urn:pdh:record-type:bill` | An amount due for a product, service, tax, or utility. |
| `urn:pdh:record-type:debt` | An obligation owed by or to the user. |
| `urn:pdh:record-type:financial-asset` | A financial asset position or reference. |
| `urn:pdh:record-type:insurance-policy` | A policy and its user-relevant coverage facts. |
| `urn:pdh:record-type:legal-record` | A legal document, event, or user-owned legal note. It is not legal advice. |

### D09 Health and wellbeing

Domain URI: `urn:pdh:domain:health`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:health-condition` | A user-recorded health condition or concern. |
| `urn:pdh:record-type:health-measurement` | A measured health or body value with time and unit. |
| `urn:pdh:record-type:medication` | A medication reference or regimen. |
| `urn:pdh:record-type:treatment` | A treatment, therapy, or care plan reference. |
| `urn:pdh:record-type:health-activity` | Exercise, sleep, recovery, or another wellbeing activity. |
| `urn:pdh:record-type:meal` | A meal or nutrition observation. |
| `urn:pdh:record-type:mood-observation` | A time-bound self-observation of mood or feeling. |

These records are personal observations unless an extension explicitly carries
verifiable clinical provenance. PDH does not convert them into medical advice.

### D10 Home, possessions, and consumption

Domain URI: `urn:pdh:domain:home-assets`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:residence` | A home or residence context. |
| `urn:pdh:record-type:physical-item` | A physical possession or item of interest. |
| `urn:pdh:record-type:vehicle` | A vehicle owned, used, or tracked by the user. |
| `urn:pdh:record-type:inventory` | A bounded collection of physical items and quantities. |
| `urn:pdh:record-type:purchase` | A completed or planned purchase. |
| `urn:pdh:record-type:warranty` | A warranty or guarantee and its scope. |
| `urn:pdh:record-type:maintenance-record` | Maintenance performed, planned, or observed for an asset. |

### D11 Places and travel

Domain URI: `urn:pdh:domain:places-travel`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:place` | A geographic or user-defined place. |
| `urn:pdh:record-type:trip` | A bounded journey or travel project. |
| `urn:pdh:record-type:itinerary` | An ordered travel plan. |
| `urn:pdh:record-type:reservation` | A booking or reservation reference. |
| `urn:pdh:record-type:route` | A path between places. |

### D12 Communication, media, and digital assets

Domain URI: `urn:pdh:domain:communication-media`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:conversation` | A conversation container or summary. |
| `urn:pdh:record-type:message` | One communication message or imported message reference. |
| `urn:pdh:record-type:document` | A document description; original bytes remain an attachment. |
| `urn:pdh:record-type:image` | An image description; original bytes remain an attachment. |
| `urn:pdh:record-type:audio` | An audio description; original bytes remain an attachment. |
| `urn:pdh:record-type:video` | A video description; original bytes remain an attachment. |
| `urn:pdh:record-type:dataset` | A dataset description and its provenance. |
| `urn:pdh:record-type:software-reference` | A non-secret reference to software, configuration, or a digital tool. |

### D13 Reflection and life history

Domain URI: `urn:pdh:domain:reflection-history`

| Stable record type | Scope |
| --- | --- |
| `urn:pdh:record-type:journal-entry` | A dated personal journal entry. |
| `urn:pdh:record-type:memory` | A remembered event or recollection, without claiming objective verification. |
| `urn:pdh:record-type:experience` | A bounded personal experience and its context. |
| `urn:pdh:record-type:personal-evaluation` | A personal assessment of an item, period, choice, or outcome. |

## 3. PARA as an actionability view

PDH adopts the useful distinction in PARA without turning PARA folders into
record meaning:

- **Projects** are `urn:pdh:record-type:project` records: finite efforts with a
  concrete outcome and timeframe.
- **Areas** are `urn:pdh:record-type:area` records: ongoing responsibilities.
- **Resources** are `urn:pdh:record-type:resource-collection` records: topics or
  interests that collect reusable material.
- **Archives** are records whose core `state` is `archived`. Archive is a
  lifecycle state, not a semantic type or a fourth copy of the data.

A record MAY support several projects, belong to several areas, and be useful
to several resource collections at the same time. Those contexts are relations,
not duplicated records. Archiving preserves UUID, type, caption, provenance,
content, and context relations. Restoring changes state back to `active`.

An application MAY offer an Inbox for unprocessed captures. Inbox is a view,
not a portable semantic type. It can be derived from a local workflow flag or
from the absence of a selected organizational context.

## 4. Concept schemes and labels

PDH follows the SKOS separation between concepts, labels, and semantic links:

- a concept has a stable UUID and `urn:pdh:record-type:concept`;
- its content carries a stable notation and concept-scheme URI;
- preferred and alternate labels may be multilingual and may change;
- `http://www.w3.org/2004/02/skos/core#broader` asserts one immediate broader
  concept;
- `http://www.w3.org/2004/02/skos/core#related` asserts a symmetric associative
  connection;
- transitive broader/narrower paths are derived by consumers and are not copied
  into every record.

A concept may have more than one broader concept. A broader hierarchy MUST be
acyclic. The same concept pair MUST NOT be both hierarchical and related.

## 5. Core relationship registry

Relations point from the record containing the relation to the target. An
inverse named below is a query result unless a later profile explicitly requires
materialization; producers SHOULD NOT store both directions merely for display.

| Predicate | Source to target meaning | Derived inverse or rule |
| --- | --- | --- |
| `urn:pdh:relation:classified-as` | Item to concept | Internal target must be `concept`. |
| `http://www.w3.org/2004/02/skos/core#broader` | Narrower concept to immediate broader concept | `skos:narrower` is derived; acyclic. |
| `http://www.w3.org/2004/02/skos/core#related` | Concept to associated concept | Symmetric and non-transitive. |
| `urn:pdh:relation:part-of` | Component to containing whole | `has-part` is derived; acyclic. |
| `urn:pdh:relation:supports-project` | Item to project it helps complete | Internal target must be `project`. |
| `urn:pdh:relation:belongs-to-area` | Item to ongoing area of responsibility | Internal target must be `area`. |
| `urn:pdh:relation:resource-for` | Item to resource collection | Internal target must be `resource-collection`. |
| `urn:pdh:relation:about` | Item to its subject | Does not imply ownership or truth. |
| `urn:pdh:relation:references` | Item to a cited or mentioned target | Does not fetch the target. |
| `urn:pdh:relation:involves` | Event, project, or interaction to a participant | Does not grant contact permission. |
| `urn:pdh:relation:depends-on` | Dependent item to prerequisite | Acyclic in the portable core. |
| `urn:pdh:relation:produces` | Activity or project to its output | Output may also be a deliverable. |
| `urn:pdh:relation:located-at` | Item or event to a place | Location precision is implementation- and consent-dependent. |
| `urn:pdh:relation:derived-from` | Derived item to source item | Source remains independently addressable. |
| `urn:pdh:relation:supersedes` | Replacement item to prior item | Acyclic; does not delete the prior item. |
| `urn:pdh:relation:version-of` | Version or rendition to its lineage root | Identity and revision remain distinct. |

Duplicate relations in one record are invalid. Self-relations are invalid for
hierarchical, containment, dependency, and supersession predicates.

When a connection needs its own dates, status, content, provenance, or lifecycle,
it MUST be modeled as a record rather than hidden in an inline relation. Examples
include employment, a personal relationship, a contract, or a meeting. The new
record then links its participants and context.

No relation grants authorization to read, publish, train, contact, execute,
notify, pay, or retrieve external content. Authorization remains outside the
portable knowledge graph and is handled by the receiving service with explicit
user action.

## 6. Extension and compatibility rules

An implementation may add a type under a URI namespace it controls. It MUST
publish a stable scope note and versioned schema. Once published, a URI's meaning
MUST NOT be reassigned. A materially different meaning receives a new URI.

Unknown types and relations remain portable URIs. A consumer may preserve and
relay them even when it cannot provide a specialized editor. A user-selected
caption never serves as a type discriminator.

The initial tree is extensible, not exhaustive. Adding a domain or type does not
change existing URIs. Removing a type from a future preferred view deprecates it;
it does not erase or reinterpret existing records.

## 7. Worked synthetic connection

The example `examples/taxonomy-and-relations.json` carries one synthetic work
procedure with an editable caption. Its type remains
`urn:pdh:record-type:work-procedure` while it is simultaneously:

- classified as a synthetic employment concept;
- linked to a finite project;
- linked to an ongoing career area; and
- available in a career resource collection.

Renaming or archiving that procedure does not change its UUID or semantic type.
The example contains no real person, employer, account, or personal data.

## 8. References

- [The PARA Method by Tiago Forte](https://fortelabs.com/blog/para/)
- [W3C SKOS Reference](https://www.w3.org/TR/skos-reference/)
- [W3C SKOS Primer](https://www.w3.org/TR/skos-primer/)
- [W3C PROV-O](https://www.w3.org/TR/prov-o/)
