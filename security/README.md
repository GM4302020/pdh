# PDH Security and Sharing Contract

Status: `0.1.0-draft.1` — design and acceptance criteria only.

This directory defines the security boundary that must be satisfied before a
real Personal Data Hub is imported, exported, shared, or connected to a
host account. It contains no personal data, production credentials,
cryptographic keys, or executable cryptography.

It extends the portable data model in `../core/`. It does not
replace a qualified security review, and it makes no claim that a format or an
application is unbreakable.

All PDH work follows the portable, owner-controlled knowledge principle in
`../pdh-d149-charter/GOVERNING-PRINCIPLE.md`.

## Contents

- `SECURITY-AND-SHARING-CONTRACT.md`: normative security and consent rules.
- `THREAT-MODEL.md`: threats, limits, controls, and required evidence.
- `ACCEPTANCE-PLAN.md`: the tests and review evidence required before use with
  real data.
- `OPEN-SOURCE-READINESS.md`: the public-release gates owned by the PDH public release process.
- `WIRE-FORMAT.md`: bounded binary layout and protected-header contract.
- `REVIEW-PACKET.md`: scope for an independent cryptographic review.

## Status boundary

This is deliberately not a public release. the PDH security contract must be reviewed and its
acceptance plan passed with synthetic fixtures before the PDH reference implementation creates a reference
reader/writer. A real owner-to-host account association always requires an
explicit authenticated consent step; it is never inferred from matching data.
