# Contributing to PDH

Thank you for helping improve PDH.

## Ground rules

1. **Synthetic data only.** Never add real personal data, real names, real
   identifiers, credentials, passphrases, or keys to issues, pull requests,
   examples, fixtures, or test vectors.
2. **English only** in all repository files, issues, and pull requests.
3. **No vendor lock-in.** A change must not make a specific model, embedding,
   retrieval method, MCP server, network service, or vendor account a
   requirement for validating, keeping, or moving a package.
4. **Derived data is never authoritative.** Chunks, embeddings, and indexes
   stay rebuildable and, when exported, only inside the encrypted payload.
5. **History is preserved.** Changes must keep immutable revisions, immediate
   parent links, `expected_revision` conflict detection, and tombstones.

## Making a change

1. Open an issue first for any change to the specification, schemas, or wire
   format, and describe the problem, the proposal, and its compatibility impact.
2. Keep each pull request focused. Update the specification text, schema,
   synthetic examples, and tests together.
3. Run every test suite before submitting:

   ```sh
   pip install -r reference/requirements.txt
   (cd core && python -m unittest discover -s tests)
   (cd security && python -m unittest discover -s tests)
   (cd reference && python -m unittest discover -s tests)
   ```

4. If a change touches a file listed in `core/REVIEW-BASELINE.json`, it starts a
   new numbered review baseline; say so in the pull request.

## Conduct

Be respectful and constructive. Harassment, personal attacks, and sharing other
people's private data are not accepted. Maintainers may remove content or
contributors that break these rules.

## License of contributions

By contributing, you agree that your contribution is licensed under the MIT
License of this repository.
