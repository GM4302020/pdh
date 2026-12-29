# PDH portable data specification: local review draft

This directory contains the PDH core working draft for review. It is not a public
release, an encrypted `.pdh` container, or production software. It uses only
synthetic data.

All PDH work follows the portable, owner-controlled knowledge principle in
`../pdh-d149-charter/GOVERNING-PRINCIPLE.md`.

## Contents

- `SPECIFICATION.md`: normative logical package draft.
- `STRUCTURE-AND-RULES.md`: consolidated tree and governing rules for review.
- `TAXONOMY-AND-RELATIONS.md`: initial stable semantic tree, PARA view, and
  relationship registry.
- `RECORD-TYPES.md`: minimum value contracts for the first implemented types.
- `FILE-INGESTION-AND-CONFIRMATION.md`: portable registration of physical-file
  location and owner-confirmed extracted knowledge.
- `MIGRATION-PDH1.md`: compatibility boundary for the earlier PDH1 prototype.
- `REVIEW.md`: every accepted decision with its basis and evidence, the open
  questions register with owner cards, and the numbered review baselines.
- `REVIEW-BASELINE.json`: SHA-256 digest list of the frozen review baseline.
- `schema/pdh-package-0.1.schema.json`: JSON Schema 2020-12 definition.
- `examples/`: three synthetic package profiles, one taxonomy and relationship
  example, one revision/restore example, and one synthetic attachment.
- `tools/validate.py`: local schema, semantic, and embedded-blob validator.
- `tools/review_baseline.py`: checks or rewrites the review baseline digest list.
- `tests/`: positive and negative conformance checks, the review consistency
  check, and the review baseline check.

## Local review command

From this directory:

```text
python -m unittest discover -s tests -v
```

To validate one manifest without accessing the network:

```text
python tools/validate.py examples/excerpt.json
python tools/validate.py examples/self-contained.json --member-root examples
```

The existing `jsonschema` dependency is required. The checks use no network,
credentials, or real personal data.

## Important boundary

The draft defines portable logical data. Encryption, key recovery, archive byte
layout, signatures, authorization, and secure deletion belong to the PDH security contract and must
be independently reviewed before any security claim or use with real data.
