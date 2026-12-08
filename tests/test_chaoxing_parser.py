import json
import unittest
from chaoxing_parser import parse_chaoxing_page_text

class ChaoxingParserTests(unittest.TestCase):
    def test_questions_and_options(self):
        result = json.loads(parse_chaoxing_page_text("1. 问题？\nA. 甲\nB. 乙\n2、第二题"))
        self.assertEqual(result["question_count"], 2)
        self.assertEqual(result["questions"][0]["options"]["A"], "甲")
        self.assertIn("问题", result["questions"][0]["stem"])
    def test_limits(self):
        self.assertFalse(json.loads(parse_chaoxing_page_text(" "))["ok"])
        self.assertFalse(json.loads(parse_chaoxing_page_text("x" * 30001))["ok"])
    def test_verification_warning(self):
        self.assertTrue(json.loads(parse_chaoxing_page_text("滑动验证"))["verification_warning"])

if __name__ == "__main__":
    unittest.main()
