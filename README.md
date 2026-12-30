# PDH — Portable Personal Data Hub

[![tests](https://github.com/GM4302020/pdh/actions/workflows/tests.yml/badge.svg)](https://github.com/GM4302020/pdh/actions/workflows/tests.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25786869.svg)](https://doi.org/10.5281/zenodo.25786869)
[![PyPI](https://img.shields.io/pypi/v/pdh-tools?include_prereleases&label=pdh-tools)](https://pypi.org/project/pdh-tools/)

PDH is an open, vendor-neutral format for carrying a person's knowledge between
products, models, and providers without losing its history, structure, or
consent boundaries. A `.pdh` package is an owner-selected, portable export of a
larger personal knowledge hub: complete, an excerpt, or references only.

> **Status: draft `0.1.0-draft.3`, not a published standard.** The specification,
> schemas, and reference tools are under review. The security design has **not**
> been independently reviewed. Do not use PDH to protect real personal data yet.

## What PDH covers

| Area | What is defined |
|---|---|
| Records | Stable UUID identity, immutable URI types, editable captions, BCP 47 language, typed content blocks |
| Semantic tree | Thirteen stable domains (`D01`–`D13`) and a versioned record-type vocabulary, independent of any user interface |
| History | Immutable revisions, immediate parent links, a two-revision fallback window, additive restore, `expected_revision` conflict detection, tombstones |
| Partial export | `self-contained`, `excerpt`, and `references-only` profiles that declare what they include and what they omit |
| Relations | Directed, typed relations between records, including targets outside a partial package |
| Files | Attachment descriptors with media type, byte length, SHA-256 digest, and embedded or external disposition |
| Provenance | Source, capture time, and verification level for every record; AI-derived content is separate and labelled |
| Security contract | Authenticated encryption envelope (`pdh-secure-1`), bounded secure header, sharing grants with scope and expiry |
| Derived data | Chunks, embeddings, and indexes are rebuildable and never the only copy; when exported they travel only inside the encrypted payload |

PDH does not require any particular model, embedding, retrieval method, MCP
server, network connection, or vendor account to validate, keep, or move a
package.

## Repository layout

| Folder | Contents |
|---|---|
| [`docs/`](docs/GOVERNING-PRINCIPLE.md) | Governing principle: portable, owner-controlled knowledge; [interoperability with Portable Memory](docs/INTEROP-PORTABLE-MEMORY.md) |
| [`core/`](core/README.md) | Portable data specification, structure and rules, taxonomy and relations, record types, file ingestion, PDH1 migration boundary, JSON Schema, synthetic examples, validator, tests, and the frozen review baseline |
| [`security/`](security/README.md) | Threat model, security and sharing contract, wire format, secure-header and sharing-grant schemas, validators, tests |
| [`reference/`](reference/README.md) | Reference reader/writer for `pdh-secure-1` over the portable data layer, synthetic test vectors, and the PDH1 migration pipeline |

## Quick start

Command line tools from [PyPI](https://pypi.org/project/pdh-tools/) (drafts are pre-releases, hence `--pre`):

```sh
pip install --pre "pdh-tools[reference]"
pdh version
pdh validate core/examples/self-contained.json --member-root core/examples
```

From a clone of this repository:

```sh
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r reference/requirements.txt
(cd core && python tools/validate.py examples/self-contained.json)
(cd core && python -m unittest discover -s tests)
(cd security && python -m unittest discover -s tests)
(cd reference && python -m unittest discover -s tests)
```

All examples, fixtures, and test vectors are fully synthetic.

## Relation to other formats

PDH was designed after reviewing existing work on portable AI memory and
personal data. The closest project is
[Portable Memory (`.mem`)](https://github.com/MacPaw/portable-memory) (MIT),
which defines typed memory kinds, tombstones, and signed manifests but
deliberately leaves encryption to an outer envelope and has no per-record
revision chain, declared partial export, or consent model. PDH aims to be
complementary: an encrypted, history-preserving, consent-aware envelope and
record model, with a two-way `.mem` ⇄ `.pdh` [mapping draft](docs/INTEROP-PORTABLE-MEMORY.md). Other related
work includes the [Open Memory Protocol](https://github.com/SMJAI/open-memory-protocol),
the [Open Knowledge Format](https://github.com/open-knowledge-format/open-knowledge-format),
MCP knowledge-graph memory servers, and Solid personal data stores.

## News

Announcements and independent coverage are tracked in [NEWS.md](NEWS.md).

## Contributing and security

- Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request.
- Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).
- Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Citing

GitHub's "Cite this repository" button uses [CITATION.cff](CITATION.cff). Every release is archived on
Zenodo: cite all versions with [10.5281/zenodo.25786869](https://doi.org/10.5281/zenodo.25786869).

## License

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
