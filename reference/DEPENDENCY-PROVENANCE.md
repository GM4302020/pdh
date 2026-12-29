# PDH Reference Dependency Provenance

Status: synthetic-reference test environment only.

| Package | Exact version | Role | Upstream/license evidence | Limit |
| --- | --- | --- | --- | --- |
| `argon2-cffi` | `25.1.0` | Argon2id key derivation | [PyPI](https://pypi.org/project/argon2-cffi/) | Not a key-management service |
| `argon2-cffi-bindings` | `26.2.0` | Native Argon2 bindings | [PyPI](https://pypi.org/project/argon2-cffi-bindings/) | Transitive runtime component |
| `cryptography` | `46.0.1` | AES-256-GCM | [PyPI](https://pypi.org/project/cryptography/) | No HPKE implementation is used here |
| `cffi` | `2.1.1` | Native binding support | [PyPI](https://pypi.org/project/cffi/) | Transitive runtime component |
| `pycparser` | `3.12` | CFFI parser support | [PyPI](https://pypi.org/project/pycparser/) | Transitive runtime component |
| `rfc8785` | `0.1.4` | RFC 8785 JSON canonicalization | [Trail of Bits source](https://github.com/trailofbits/rfc8785.py) | JCS serialization only |
| `jsonschema` | `4.26.0` | Runs the PDH core JSON Schema 2020-12 validator | [PyPI](https://pypi.org/project/jsonschema/) | The installed set checks the `uuid` format; `uri` and `date-time` formats are not enforced by this set, and the PDH core validator parses timestamps itself |
| `jsonschema-specifications` | `2025.9.1` | JSON Schema meta-schemas | [PyPI](https://pypi.org/project/jsonschema-specifications/) | Transitive runtime component |
| `referencing` | `0.37.0` | JSON Schema reference resolution | [PyPI](https://pypi.org/project/referencing/) | Transitive runtime component |
| `rpds-py` | `2026.6.3` | Persistent data structures for `referencing` | [PyPI](https://pypi.org/project/rpds-py/) | Transitive runtime component |
| `attrs` | `26.1.0` | Class helpers for `jsonschema` | [PyPI](https://pypi.org/project/attrs/) | Transitive runtime component |
| `typing_extensions` | `4.16.0` | Typing support for `referencing` | [PyPI](https://pypi.org/project/typing-extensions/) | Transitive runtime component |

`requirements.txt` pins every currently observed runtime dependency exactly.
Before a public release, the PDH public release process must independently verify licenses, source
integrity, supported-platform wheels, advisories, and reproducible installation
policy. This table is not an audit or a security approval.
