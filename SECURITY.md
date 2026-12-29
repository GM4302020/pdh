# Security Policy

## Status of security claims

PDH is a draft. Its threat model, security contract, and reference
implementation have **not** been independently reviewed. No version of PDH is
currently claimed to be safe for protecting real personal data. Any future claim
will name the reviewed version, the reviewer, and the exact scope of the review.

## Reporting a vulnerability

Please report suspected vulnerabilities **privately** through GitHub's
"Report a vulnerability" button on the repository's **Security** tab
(private vulnerability reporting). Do not open a public issue, and do not include
real personal data, passphrases, or keys in a report; use synthetic data only.

Please include the affected file or section, the PDH format version, a minimal
synthetic reproduction, and the impact you expect.

## Scope

In scope: the specifications, schemas, validators, reference reader/writer, and
synthetic test vectors in this repository.

Out of scope: third-party hosts or products that implement PDH, and
dependencies, which should be reported to their own maintainers.

## Supported versions

Only the latest commit on the default branch is supported while PDH is in draft.
