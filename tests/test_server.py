import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

TEMP = tempfile.TemporaryDirectory()
os.environ["STUDYMATE_DATA_DIR"] = TEMP.name
os.environ["STUDYMATE_DB_PATH"] = str(Path(TEMP.name) / "test.sqlite3")

import server


class StudyMateTests(unittest.TestCase):
    def test_save_list_search_delete_mistake(self):
        saved = server.save_mistake("光合作用是什么？", "植物利用光能合成有机物", "基础概念", "生物")
        self.assertIn("已保存", saved)
        rows = server.list_mistakes("生物")
        self.assertIn("光合作用", rows)
        found = server.search_mistakes("有机物")
        self.assertIn("光合作用", found)
        mistake_id = int(saved.rsplit("：", 1)[1].rstrip("。"))
        self.assertIn("已删除", server.delete_mistake(mistake_id))
        self.assertIn("没有错题", server.list_mistakes("生物"))

    def test_save_course_note(self):
        notes_dir = Path(TEMP.name) / "notes"
        with patch.object(server, "NOTES_DIR", notes_dir):
            saved = server.save_course_note("英语", "一般现在时", "主语 + be 动词 + 表语")
            self.assertIn("已保存课程资料", saved)
            results = server.search_course_notes("一般现在时")
            self.assertIn("主语", results)

    def test_empty_inputs(self):
        self.assertIn("不能为空", server.save_mistake(" ", "答案"))


if __name__ == "__main__":
    unittest.main()
