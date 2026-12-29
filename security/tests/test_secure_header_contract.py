from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "tools" / "validate_secure_header.py"
ALLOWED = ROOT / "examples" / "secure-header-allowed.json"
REJECTED = ROOT / "examples" / "secure-header-rejected.json"


class SecureHeaderContractTests(unittest.TestCase):
    def run_validator(self, fixture: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(VALIDATOR), str(fixture)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_minimal_synthetic_header_is_valid(self) -> None:
        result = self.run_validator(ALLOWED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('"result": "VALID"', result.stdout)

    def test_header_with_private_title_and_wrong_frame_count_is_rejected(self) -> None:
        result = self.run_validator(REJECTED)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        errors = json.loads(result.stdout)["errors"]
        self.assertIn("unknown or sensitive header field(s): title", errors)
        self.assertIn("header contains a prohibited personal field: title", errors)
        self.assertIn("ciphertext_lengths must have one entry per object", errors)


if __name__ == "__main__":
    unittest.main()
