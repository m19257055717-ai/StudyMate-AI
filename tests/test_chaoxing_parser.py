import json
import unittest

from chaoxing_parser import parse_chaoxing_page_text


class ChaoxingParserTests(unittest.TestCase):
    def test_extracts_question_and_options(self):
        result = json.loads(parse_chaoxing_page_text(
            "第一章\n1. 下列哪项正确？\nA. 选项甲\nB. 选项乙\n2、第二题\nC、选项丙"
        ))
        self.assertTrue(result["ok"])
        self.assertEqual(result["question_count"], 2)
        self.assertEqual(result["questions"][0]["options"]["A"], "选项甲")
        self.assertIn("下列哪项正确", result["questions"][0]["stem"])

    def test_empty_and_oversized_input(self):
        self.assertFalse(json.loads(parse_chaoxing_page_text(" "))["ok"])
        self.assertFalse(json.loads(parse_chaoxing_page_text("x" * 30001))["ok"])

    def test_verification_warning(self):
        result = json.loads(parse_chaoxing_page_text("请完成滑动验证"))
        self.assertIn("本人完成验证", result["verification_warning"])


if __name__ == "__main__":
    unittest.main()
