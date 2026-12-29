# PDH file ingestion and owner confirmation

Status: PDH core local review draft. This document uses only synthetic examples and
does not authorize a host to read, upload, fetch, or retain a user's files.

## The two portable registrations

When a compatible host accepts a physical file, the PDH result has two separate
registrations:

1. **Physical-file location.** The attachment descriptor records the file's
   digest, media type, byte length, and its portable location: `member_path` for
   an embedded package member or `locator` for an external owner-managed
   location. The location is a reference, not permission to fetch it.
2. **Owner-confirmed knowledge.** If an Agent extracts knowledge from the file,
   the canonical record names its source attachment IDs, extraction scope, and
   owner confirmation in `ingestion`. The record itself carries only what the
   owner chose to keep.

The two registrations remain independent. A user may retain a file without any
extracted knowledge, or retain confirmed knowledge while exporting only an
external reference to the original file where the selected package profile
permits it.

## Capability-neutral processing

PDH does not require a host to understand audio, images, video, PDFs, receipts,
QR codes, or any other media. A capable host may propose an extraction, but it
must not turn the proposal into canonical PDH knowledge until the owner confirms
the selected scope. The protocol therefore remains interoperable between a
text-only host and a multimodal host.

## Owner choices

`metadata-only` is appropriate when the owner wants only a small fact, such as
that a film was watched. `key-facts`, `summary`, `transcript`, and
`structured-extraction` describe progressively different retained knowledge;
they do not force a host to create all of them. `custom` requires the host to
describe the chosen scope in a versioned extension without weakening this
confirmation rule.

## Non-negotiable boundaries

- A storage locator is not a credential and must never contain one.
- A host must not dereference an external locator without separate owner action.
- Unconfirmed extraction is temporary proposal material, not a canonical record
  and not exportable as confirmed knowledge.
- Importing a `.pdh` package does not grant an Agent access to source files or
  authorize new extraction.
