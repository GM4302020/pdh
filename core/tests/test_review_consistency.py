"""Mechanical consistency of REVIEW.md with the draft specification, tests, and version (core review)."""

import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REVIEW = (ROOT / "REVIEW.md").read_text(encoding="utf-8")
OWNER_CARDS = {"security", "reference", "retrieval", "release", "host-integration"}
DERIVED_INDEX_TERMS = ("embedding", "chunk", "vector", "prompt")
PERSIAN_SCRIPT_RANGES = ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF), (0x200C, 0x200C))
PERSIAN_SCRIPT = re.compile("[" + "".join(f"{chr(start)}-{chr(end)}" for start, end in PERSIAN_SCRIPT_RANGES) + "]")


def review_section(title):
    match = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", REVIEW, re.M | re.S)
    if match is None:
        raise AssertionError(f"REVIEW.md has no section {title!r}")
    return match.group(1)


def numbered_items(text):
    return [(int(number), body) for number, body in re.findall(r"^(\d+)\. (.*?)(?=^\d+\. |\Z)", text, re.M | re.S)]


def defined_tests():
    names = set()
    for path in (ROOT / "tests").glob("test_*.py"):
        names |= set(re.findall(r"^\s+def (test_\w+)\(", path.read_text(encoding="utf-8"), re.M))
    return names


def has_section(file_name, number):
    text = (ROOT / file_name).read_text(encoding="utf-8")
    return re.search(rf"^#{{2,3}} {re.escape(number)}[. ]", text, re.M) is not None


def draft_files():
    return [
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and not any(part == "__pycache__" or part.startswith(".") for part in path.relative_to(ROOT).parts)
        and path.suffix != ".pyc"
    ]


class ReviewConsistencyTests(unittest.TestCase):
    def test_every_decision_cites_an_existing_section_and_evidence(self):
        decisions = numbered_items(review_section("Decisions accepted for the review baseline"))
        self.assertEqual([number for number, _ in decisions], list(range(1, len(decisions) + 1)))
        self.assertGreaterEqual(len(decisions), 22)
        tests = defined_tests()
        for number, body in decisions:
            with self.subTest(decision=number):
                line = re.search(r"^\s+Basis: (.+?)\. Evidence: (.+)$", body, re.M)
                self.assertIsNotNone(line, "missing Basis/Evidence line")
                for reference in line.group(1).split("; "):
                    parsed = re.fullmatch(r"`([A-Z0-9-]+\.md)`(?: §(\d+(?:\.\d+)?))?", reference)
                    self.assertIsNotNone(parsed, reference)
                    self.assertTrue((ROOT / parsed.group(1)).is_file(), reference)
                    if parsed.group(2):
                        self.assertTrue(has_section(parsed.group(1), parsed.group(2)), reference)
                evidence = line.group(2)
                if evidence.startswith("normative text only: "):
                    self.assertGreater(len(evidence), len("normative text only: ") + 20, "reason is too short")
                    continue
                self.assertRegex(evidence, r"^`test_\w+`(, `test_\w+`)*\.$")
                cited = re.findall(r"`(test_\w+)`", evidence)
                self.assertEqual(set(cited) - tests, set(), "cited test does not exist")

    def test_every_open_question_names_its_owner_card(self):
        questions = numbered_items(review_section("Open questions register"))
        self.assertGreater(len(questions), 0)
        self.assertEqual([number for number, _ in questions], list(range(1, len(questions) + 1)))
        for number, body in questions:
            with self.subTest(question=number):
                owner = re.search(r"Owner: ([a-z-]+)\.", body)
                self.assertIsNotNone(owner, "missing owner card")
                self.assertIn(owner.group(1), OWNER_CARDS)

    def test_the_format_version_is_identical_everywhere(self):
        schema = json.loads((ROOT / "schema" / "pdh-package-0.1.schema.json").read_text(encoding="utf-8"))
        version = schema["properties"]["format_version"]["const"]
        title = (ROOT / "SPECIFICATION.md").read_text(encoding="utf-8").split("\n", 1)[0]
        self.assertEqual(title, f"# PDH Portable Data {version}")
        self.assertTrue(version.startswith("0.1."), "schema file name and format version disagree")
        for path in sorted((ROOT / "examples").glob("*.json")):
            with self.subTest(example=path.name):
                self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["format_version"], version)
        self.assertIn(f"`{version}`", REVIEW)
        baseline = json.loads((ROOT / "REVIEW-BASELINE.json").read_text(encoding="utf-8"))
        self.assertEqual(baseline["format_version"], version)

    def test_the_semantic_tree_has_thirteen_stable_domains(self):
        expected = [f"D{number:02d}" for number in range(1, 14)]
        taxonomy = (ROOT / "TAXONOMY-AND-RELATIONS.md").read_text(encoding="utf-8")
        structure = (ROOT / "STRUCTURE-AND-RULES.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^### (D\d\d) ", taxonomy, re.M), expected)
        self.assertEqual(re.findall(r"-- (D\d\d) ", structure), expected)
        self.assertIn("D03 Work and career", structure)

    def test_the_schema_requires_no_derived_index_field(self):
        schema_text = (ROOT / "schema" / "pdh-package-0.1.schema.json").read_text(encoding="utf-8").lower()
        for term in DERIVED_INDEX_TERMS:
            self.assertNotIn(term, schema_text)

    def test_public_draft_files_are_english_only(self):
        for path in draft_files():
            if path.suffix in {".md", ".json", ".py", ".txt"}:
                with self.subTest(path=path.relative_to(ROOT).as_posix()):
                    self.assertIsNone(PERSIAN_SCRIPT.search(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
