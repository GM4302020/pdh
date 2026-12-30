# Changelog

All notable changes to PDH are listed here. PDH uses semantic versioning once it
reaches `1.0.0`; before that, any draft may change incompatibly.

## 0.1.0-draft.3.1 — packaging and citation

The format is unchanged: packages still declare `format_version` `0.1.0-draft.3`.

- `pdh-tools` Python package with the `pdh` command line (`validate`, `header`,
  `grant`, `version`) and trusted PyPI publishing.
- Citation metadata (`CITATION.cff`, `.zenodo.json`), issue and pull request
  templates, and continuous integration on two Python versions.
- Informative two-way mapping draft with Portable Memory (`.mem`).

## 0.1.0-draft.3 — initial public draft

- Portable data specification, structure and rules, taxonomy and relations, and
  record types, with JSON Schema 2020-12, synthetic examples, a validator, and
  tests (core review baseline 1).
- Security and sharing contract, threat model, `pdh-secure-1` wire format,
  secure-header and sharing-grant schemas, validators, and tests.
- Reference reader/writer, synthetic test vectors, and the PDH1 migration
  pipeline.
- Security design not yet independently reviewed.
