import copy
import json
import sys
import unittest
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate import validate_manifest


class ScaleProfileTests(unittest.TestCase):
    def test_manifest_accepts_more_than_twenty_seven_thousand_records(self):
        document = json.loads((ROOT / "examples" / "excerpt.json").read_text(encoding="utf-8"))
        template = document["records"][0]
        records = []
        for number in range(1, 27002):
            record = copy.deepcopy(template)
            record["id"] = str(uuid.UUID(int=number))
            record["revision_id"] = str(uuid.UUID(int=number + 60000))
            record["relations"] = []
            records.append(record)
        document["records"] = records
        document["selection"]["root_record_ids"] = [records[0]["id"]]
        self.assertEqual(validate_manifest(document)["semantic"], "PASS")

    def test_manifest_accepts_more_than_twenty_seven_thousand_file_descriptors(self):
        document = json.loads((ROOT / "examples" / "references-only.json").read_text(encoding="utf-8"))
        template = document["attachments"][0]
        attachments = []
        for number in range(1, 27002):
            attachment = copy.deepcopy(template)
            attachment["id"] = str(uuid.UUID(int=number + 30000))
            attachment["locator"] = f"https://example.invalid/synthetic/{number}"
            attachments.append(attachment)
        document["attachments"] = attachments
        document["records"][0]["attachment_ids"] = [attachments[0]["id"]]
        self.assertEqual(validate_manifest(document)["semantic"], "PASS")


if __name__ == "__main__":
    unittest.main()
