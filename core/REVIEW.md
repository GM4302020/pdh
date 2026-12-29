# PDH core review record

Status: review baseline 1 of PDH Portable Data `0.1.0-draft.3`, frozen on
29 Nov 2026. This record lists every decision accepted by PDH core, the section that
states it, and the evidence that checks it. It separates PDH core decisions from
security work reserved for the PDH security contract and from later implementation work.

`tests/test_review_consistency.py` checks this record mechanically: every cited
section exists, every cited test exists, every decision has evidence or an
explicit reason why it is normative text only, every open question names an
owner card, and the format version is identical in every file.

## Decisions accepted for the review baseline

1. The portable core is a logical JSON manifest defined by JSON Schema 2020-12.
   Basis: `SPECIFICATION.md` §2. Evidence: `test_all_synthetic_profiles_are_valid`, `test_unknown_version_is_rejected`.
2. One PDH hub is not one file. A `.pdh` package is an export of a user-selected
   part of a larger hub and may contain one or many records.
   Basis: `SPECIFICATION.md` §1; `SPECIFICATION.md` §4; `STRUCTURE-AND-RULES.md` §2. Evidence: `test_missing_root_record_is_rejected`, `test_all_scope_with_partial_closure_is_rejected`.
3. There is no universal item or file-count ceiling. Implementations declare
   their own resource limits without changing the portable meaning.
   Basis: `SPECIFICATION.md` §2. Evidence: `test_schema_has_no_universal_record_or_attachment_ceiling`, `test_manifest_accepts_more_than_twenty_seven_thousand_records`, `test_manifest_accepts_more_than_twenty_seven_thousand_file_descriptors`.
4. Packages have three profiles: `self-contained`, `excerpt`, and
   `references-only`.
   Basis: `SPECIFICATION.md` §3. Evidence: `test_self_contained_profile_rejects_external_attachment`, `test_references_only_profile_rejects_embedded_attachment`.
5. Records use UUID identity, immutable URI types, monotonic revision,
   active/archived/deleted state, RFC 3339 timestamps, optional BCP 47 language,
   provenance, relations, content blocks, and attachment references.
   Basis: `SPECIFICATION.md` §5; `SPECIFICATION.md` §8. Evidence: `test_duplicate_identifier_across_record_and_attachment_is_rejected`, `test_modified_before_created_is_rejected`, `test_timestamp_offsets_are_compared_as_instants`.
6. `title` is an editable display caption, not identity or type. A material
   change of meaning creates a new record and may link back with `supersedes`.
   Basis: `SPECIFICATION.md` §5; `STRUCTURE-AND-RULES.md` §3. Evidence: `test_caption_can_change_without_changing_identity_or_semantic_type`, `test_record_transition_rejects_semantic_type_change`.
7. Every successful mutation appends an immutable snapshot with a unique
   revision ID and immediate parent. A writable hub retains the current and at
   least two immediate prior revisions when they exist.
   Basis: `SPECIFICATION.md` §5.1; `STRUCTURE-AND-RULES.md` §4. Evidence: `test_complete_two_revision_fallback_window_is_valid`, `test_fallback_window_rejects_missing_immediate_revision`, `test_history_rejects_duplicate_revision_id`, `test_history_rejects_broken_parent_pointer`.
8. Restore appends a new revision linked to both the latest parent and selected
   restore source. It never rewinds the current pointer or deletes the mistake.
   Basis: `SPECIFICATION.md` §5.1; `STRUCTURE-AND-RULES.md` §4. Evidence: `test_restore_revision_is_newer_than_source_and_parented_to_latest`, `test_restore_requires_source_revision_number`, `test_restore_source_id_and_number_must_match`.
9. Mutations carry `expected_revision`; a stale value is an explicit conflict,
   never a silent overwrite. Full snapshots are required for the minimum
   fallback window; unchanged attachment bytes may be shared by digest.
   Basis: `SPECIFICATION.md` §5.1; `STRUCTURE-AND-RULES.md` §5. Evidence: `test_expected_revision_rejects_silent_stale_overwrite`, `test_record_transition_rejects_non_increasing_revision`, `test_revisions_share_one_unchanged_attachment_descriptor`.
10. A current-only package omits history for lightweight transfer. An
    include-history package declares numeric or all depth and complete or partial
    closure. Hard erasure explicitly overrides revision retention.
    Basis: `SPECIFICATION.md` §3; `SPECIFICATION.md` §5.1; `STRUCTURE-AND-RULES.md` §8. Evidence: `test_current_only_rejects_carried_revision_history`, `test_partial_history_may_declare_an_omitted_revision`, `test_complete_all_history_accepts_full_chain`, `test_complete_all_history_rejects_missing_first_revision`.
11. Deleted records are content-free tombstones so an older copy cannot silently
    revive deleted user data during a merge.
    Basis: `SPECIFICATION.md` §5. Evidence: `test_deleted_record_is_a_content_free_tombstone`, `test_deleted_record_rejects_title_or_content`.
12. Original physical files are optional. Embedded files carry exact length and
    SHA-256; external files carry a locator that validation never fetches.
    Basis: `SPECIFICATION.md` §7. Evidence: `test_self_contained_blob_is_present_and_matches_digest`, `test_tampered_embedded_blob_is_rejected`, `test_missing_embedded_blob_is_rejected`, `test_validator_never_fetches_external_locator`.
13. The initial semantic tree has 13 stable domains, including a dedicated Work
    and Career branch. Labels are replaceable; stable URIs and scope notes carry
    interoperable meaning. Extensions may add versioned types without reusing an
    existing URI for a different meaning.
    Basis: `TAXONOMY-AND-RELATIONS.md` §2; `TAXONOMY-AND-RELATIONS.md` §6; `STRUCTURE-AND-RULES.md` §1. Evidence: `test_the_semantic_tree_has_thirteen_stable_domains`.
14. PARA is an actionability view: projects, areas, and resource collections are
    related contexts, while Archive is the `archived` lifecycle state. PARA does
    not replace semantic record types or require data duplication.
    Basis: `SPECIFICATION.md` §6.2; `TAXONOMY-AND-RELATIONS.md` §3; `STRUCTURE-AND-RULES.md` §6. Evidence: `test_para_relation_requires_correct_internal_target_type`, `test_archived_record_keeps_content_and_semantic_type`, `test_archived_record_requires_archived_at`.
15. Typed relations make the hub a graph. Core constrained targets, duplicate
    assertions, self-relations, hierarchy conflicts, and prohibited cycles are
    validated. Rich relationships with their own time or provenance are records.
    Basis: `SPECIFICATION.md` §6; `SPECIFICATION.md` §6.1; `STRUCTURE-AND-RULES.md` §7. Evidence: `test_duplicate_relation_is_rejected`, `test_hierarchical_self_relation_is_rejected`, `test_hierarchical_cycle_is_rejected`, `test_concepts_cannot_be_both_broader_and_related`, `test_transitive_broader_path_cannot_also_be_related`.
16. Chunks, embeddings, vector indexes, prompts, decision models, and MCP are
    replaceable adapters or derived indexes, not required canonical PDH data.
    Basis: `SPECIFICATION.md` §9; `STRUCTURE-AND-RULES.md` §9. Evidence: `test_the_schema_requires_no_derived_index_field`.
17. A receiving system treats imported content as private by default. A package
    does not grant permission to publish, train, notify, pay, contact, execute,
    or fetch external resources.
    Basis: `SPECIFICATION.md` §2; `SPECIFICATION.md` §8; `STRUCTURE-AND-RULES.md` §9. Evidence: `test_validator_never_fetches_external_locator`, `test_file_loader_validates_without_writing_plaintext`.
18. PDH1 is a legacy import source. New exports do not target PDH1, and no
    lossless compatibility claim exists until synthetic round-trip tests prove it.
    Basis: `MIGRATION-PDH1.md` §1; `MIGRATION-PDH1.md` §3. Evidence: normative text only: no PDH1 reader exists in this draft; the synthetic fixtures listed in `MIGRATION-PDH1.md` section 4 belong to reference implementation
19. Public project material is English. Personal content inside a package may be
    in any language.
    Basis: `SPECIFICATION.md` §5; `README.md`. Evidence: `test_public_draft_files_are_english_only`.
20. A Decision Maker routes a request to candidate semantic locations and to one
    of four operations: answer, enrich, import, or export. It preserves the
    canonical tree, never invents a replacement taxonomy from an inference,
    mandates no model or vendor, and never grants access or replaces owner
    consent. Captions never redefine a semantic location.
    Basis: `STRUCTURE-AND-RULES.md` §2; `SPECIFICATION.md` §9. Evidence: normative text only: the Decision Maker is an operational role, not package data; its interface contract is future PDH retrieval and agent interface work step 1.
21. Every physical file carried by PDH has one portable location registration in
    its attachment descriptor: `member_path` for an embedded member or `locator`
    for an owner-managed external location. A locator is never dereferenced
    without separate owner authorization and never carries a credential.
    Basis: `SPECIFICATION.md` §7.1; `FILE-INGESTION-AND-CONFIRMATION.md`. Evidence: `test_self_contained_profile_rejects_external_attachment`, `test_references_only_profile_rejects_embedded_attachment`, `test_member_path_traversal_is_rejected`, `test_external_locator_rejects_credentials`.
22. Knowledge extracted from a physical file becomes canonical only after owner
    confirmation. The record carries an `ingestion` object with its source
    attachment IDs, the chosen extraction scope, and a timestamped owner
    confirmation; the source attachments are linked by the record. No media
    capability is required of a host.
    Basis: `SPECIFICATION.md` §7.2; `FILE-INGESTION-AND-CONFIRMATION.md`. Evidence: `test_confirmed_file_extraction_carries_source_and_owner_decision`, `test_ingestion_rejects_unconfirmed_or_unlinked_source_file`.

## Explicitly not decided by PDH core

The following remain the PDH security contract security decisions: encrypted byte-container layout,
authenticated encryption profile, password and key derivation, device-bound and
portable recovery, signatures, metadata exposure, archive extraction limits,
secure deletion, and the exact meaning and evidence of any security claim.

The following remain later implementation work: a production reader/writer,
domain-specific schema registry, MCP adapter, a host integration, public
repository, package name registration, license publication, and website material.

## Open questions register

No open question blocks review baseline 1. Each question is decided in its owner
card; a question that needs an owner decision is raised there, one at a time.

1. Can a locator carry a secret in a query string or as a signed temporary URL,
   and how is that detected or prohibited? Owner: security.
2. What are the inputs, candidate-location result, refusal result, and audit
   fields of the Decision Maker interface? Owner: retrieval.
3. How is the `custom` extraction scope described in a versioned extension, and
   how does a host declare its language and media capabilities? Owner: retrieval.
4. Which merge policy resolves an import conflict between chronology, revision
   numbers, and tombstones on the receiving side? Owner: host-integration.
5. How are domain value contracts beyond the nine types in `RECORD-TYPES.md`
   registered and versioned? Owner: host-integration.
6. What evidence proves that hard erasure removed retained snapshots and
   unreferenced bytes? Owner: security.
7. Which synthetic PDH1 fixtures establish an `importable` claim? Owner: reference.

## Review baseline

`REVIEW-BASELINE.json` lists the SHA-256 digest of every file in this draft at
review baseline 1, with text line endings normalized to LF.
`tests/test_review_baseline.py` fails when a listed file changes, disappears, or
a new file appears. reference implementation and future PDH retrieval and agent interface work build against baseline 1.

A later change does not edit baseline 1 silently. It adds a numbered baseline
entry to this section with the date, the reason, and the changed files, and
regenerates the digest list with `python tools/review_baseline.py --write`.

1. Baseline 1, 29 Nov 2026: the 19 decisions of 13 Nov 2026 plus decisions 20
   to 22 of 19 Nov 2026, the machine-checked locator credential rule, the
   consistency test, and this baseline.

## Evidence available now

- Three synthetic package profiles, one synthetic taxonomy/relationship graph,
  and one current-plus-two-prior fallback/restore graph validate independently.
- Embedded content is checked by path, exact length, and digest without loading
  the whole file into memory.
- Missing, modified, duplicate, unsupported, unsafe, and incomplete inputs have
  negative tests.
- A scale test accepts 27,001 records and a separate scale test accepts 27,001
  file descriptors.
- The validator does not access external locators and rejects a locator that
  carries userinfo credentials.
- Owner-confirmed file extraction is accepted; an unconfirmed or unlinked source
  file is rejected.
- Caption-only revision, archive lifecycle, PARA target typing, duplicate
  relations, hierarchy cycles, and SKOS hierarchy/association conflicts have
  positive or negative tests.
- Current plus two prior revisions, missing fallback history, complete/all and
  partial history, new-revision restore, parent-chain continuity, and stale-write
  conflict have positive or negative tests.
- This record is checked against the specification, the tests, and the format
  version, and the frozen file set is checked against its digest list.
- No real personal data was used.
