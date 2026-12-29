"""The frozen PDH core review baseline stays unchanged unless a new numbered baseline is recorded (step 13.5)."""

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.review_baseline import compute, differences, recorded  # noqa: E402


HELP = ("The frozen review baseline changed. Do not edit REVIEW-BASELINE.json by hand: add a numbered "
        "baseline entry with date, reason and changed files to the Review baseline section of REVIEW.md, "
        "then run python tools/review_baseline.py --write.")


class ReviewBaselineTests(unittest.TestCase):
    def test_the_frozen_review_file_set_is_unchanged(self):
        found = differences(recorded(), compute())
        self.assertEqual(found["changed"], [], HELP)
        self.assertEqual(found["missing"], [], HELP)

    def test_every_draft_file_is_in_the_baseline(self):
        self.assertEqual(differences(recorded(), compute())["unlisted"], [], HELP)

    def test_the_baseline_entry_is_recorded_in_the_review(self):
        baseline = recorded()
        review = (ROOT / "REVIEW.md").read_text(encoding="utf-8")
        self.assertIn(f"{baseline['baseline']}. Baseline {baseline['baseline']}, {baseline['frozen_on']}:", review)
        self.assertEqual(compute()["baseline"], baseline["baseline"])


if __name__ == "__main__":
    unittest.main()
