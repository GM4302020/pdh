# PDH Governing Principle: Portable, Owner-Controlled Knowledge

## Purpose

PDH exists so a person can carry, preserve, add to, and use their life,
scientific, professional, and other personal knowledge without being trapped in
one product, model, or provider. A `.pdh` package is a portable, selectable
representation of that knowledge, not merely an application cache or a RAG
index.

## Owner outcomes

An owner can keep a complete or selected part of a personal hub in a personal
vault such as an external drive or a chosen cloud store. The owner can then
move that `.pdh` package to a compatible host that already contains an empty or
populated knowledge hub, add it as selected knowledge, or obtain a selected
copy for a person, group, Agent, model, or another compatible host.

The owner controls whether an action is a copy, a move after verified receipt,
or a share. A move may delete the source only after an explicit owner decision,
successful destination validation, and a recoverable verification boundary.

## PDH-compatible host

A host supports PDH only when it can preserve the package's declared version,
ownership, scope, revision history, and consent boundaries. A host may provide
search, Agents, models, multilingual interaction, or media processing, but
those capabilities are optional host services. They must not be prerequisites
for validating, retaining, exporting, or transferring the owner's knowledge.

## Host role

A PDH-compatible host may let an authenticated owner inject a selected `.pdh`
scope into a private knowledge hub, export or share a selected scope, and use
that scope through authorized Agents. It must not turn an import, an Agent
request, or a share into a public or shared-library publication. Every
cross-owner, model, and shared use remains separately consented and auditable.

## Canonical semantic tree and decision routing

PDH defines a stable, extensible semantic tree before a person adds data. The
tree's domains, record-type URIs, and relation meanings are portable; user-facing
captions for trunks, branches, leaves, records, and views may be localized and
renamed without changing those meanings. Emptying or deleting a person's data
from a semantic location does not delete or reinterpret the location itself.
It leaves the stable location available for later owner-authorized enrichment,
subject to the applicable deletion and revision-history rules.

A personal hub may be large and may be distributed across several local files,
encrypted archives, or compatible stores. A conforming host must therefore be
able to map a selected incoming `.pdh` package to the same stable semantic
concepts even when its captions, storage layout, or user interface differ.

A **Decision Maker** is the required operational role that selects candidate
semantic locations and the requested operation from a user's request. It must
not invent a replacement taxonomy or treat a caption as the semantic identity.
The protocol does not require a particular LLM, model vendor, or retrieval
algorithm for this role. A host that offers language-independent answers must
use base models capable of the languages it claims to support.

The Decision Maker routes only these four owner-controlled operations:

1. **Answer:** find relevant canonical knowledge and prepare a response without
   making the source language an identity boundary.
2. **Enrich:** propose or perform an owner-authorized add, update, deletion, or
   history-preserving change at an existing semantic location.
3. **Import:** validate and map an incoming `.pdh` selection, including its
   chronology and revisions, before adding or merging it.
4. **Export:** prepare an owner-selected `.pdh` selection for moving, sharing,
   deleting after verified receipt, or retaining outside online systems.

Decision routing is not permission. Every operation remains constrained by
owner consent, package validation, revision rules, and the receiving host's
security contract.

## Decision rule

Every PDH design or implementation decision must answer these questions:

1. Does it preserve owner-selected scope and an interoperable `.pdh` path?
2. Can the owner retain, validate, export, and move their knowledge without a
   specific Agent, LLM, or host provider?
3. Does it keep copy, verified move, private share, and public or shared-library publication as
   distinct owner-controlled actions?
4. Does it prevent a host from inferring a broader permission than the owner
   explicitly granted?

If any answer is no, the decision does not conform to this governing principle.
