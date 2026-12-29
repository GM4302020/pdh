from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "tools" / "validate_sharing_grant.py"
ALLOWED = ROOT / "examples" / "sharing-grant-allowed.json"
REJECTED = ROOT / "examples" / "sharing-grant-rejected-ai.json"


class SharingGrantContractTests(unittest.TestCase):
    def run_validator(self, fixture: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(VALIDATOR), str(fixture)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_synthetic_least_privilege_grant_is_valid(self) -> None:
        result = self.run_validator(ALLOWED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('"result": "VALID"', result.stdout)

    def test_model_grant_without_disclosure_and_acknowledgement_is_rejected(self) -> None:
        result = self.run_validator(REJECTED)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("recipient copy-limit acknowledgement must be true", payload["errors"])
        self.assertIn("model audience requires ai_processing disclosure", payload["errors"])


if __name__ == "__main__":
    unittest.main()
