import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from compare_responses import compare


class CompareTest(unittest.TestCase):
    def test_types_are_strict(self):
        for a, b in ((1, True), (100, 100.0), ("1", 1), (None, "")):
            self.assertFalse(compare({"body": a}, {"body": b}, {})["equivalent"], (a, b))

    def test_an_ignored_value_keeps_its_type_and_date_format(self):
        cfg = {"ignore_json_paths": ["$.at", "$.id"]}
        base = {"body": {"at": "2026-01-02T03:04:05Z", "id": 1}}
        self.assertTrue(compare(base, {"body": {"at": "2027-01-02T03:04:05Z", "id": 9}}, cfg)["equivalent"])
        self.assertFalse(compare(base, {"body": {"at": "2027-01-02 03:04", "id": 9}}, cfg)["equivalent"])
        self.assertFalse(compare(base, {"body": {"at": "2027-01-02T03:04:05Z", "id": "9"}}, cfg)["equivalent"])

    def test_status_header_and_missing_field(self):
        a = {"status": 200, "headers": {"X-A": "1", "Date": "x"}, "body": {"k": 1}}
        b = {"status": 201, "headers": {"x-a": "2"}, "body": {}}
        found = compare(a, b, {"ignore_headers": ["date"]})["differences"]
        self.assertEqual(3, len(found), found)


if __name__ == "__main__":
    unittest.main()
