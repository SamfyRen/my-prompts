# -*- coding: utf-8 -*-
"""L1 文本校验的行为测试。"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import CLEAN, CLICHE3, OMNISCIENT, new_project, run, write_chapter  # noqa: E402


class TestLint(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = new_project(Path(self.tmp.name) / "p")

    def tearDown(self):
        self.tmp.cleanup()

    def test_clean_text_has_no_error(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        code, out = run("lint.py", self.root, "--chapter", "c001", "--json")
        data = json.loads(out[out.index("{"):])
        self.assertEqual(code, 0, out)
        self.assertEqual(data["total"]["ERROR"], 0)

    def test_omniscient_is_error(self):
        write_chapter(self.root, "v01_c001.md", OMNISCIENT)
        code, out = run("lint.py", self.root, "--chapter", "c001", "--json")
        self.assertEqual(code, 1, out)
        data = json.loads(out[out.index("{"):])
        self.assertGreaterEqual(data["total"]["ERROR"], 1)
        self.assertTrue(any("全知" in i["label"] for c in data["chapters"] for i in c["issues"]))

    def test_repeated_cliche_becomes_warn_not_error(self):
        write_chapter(self.root, "v01_c001.md", CLICHE3)
        code, out = run("lint.py", self.root, "--chapter", "c001", "--json")
        data = json.loads(out[out.index("{"):])
        self.assertEqual(code, 0, "陈词不应阻断提交")
        self.assertTrue(any(i["kind"] == "机械重复" for c in data["chapters"] for i in c["issues"]))

    def test_single_cliche_is_info(self):
        write_chapter(self.root, "v01_c001.md", "# 一\n\n他仿佛看见门口有人。\n")
        code, out = run("lint.py", self.root, "--chapter", "c001", "--json")
        data = json.loads(out[out.index("{"):])
        self.assertEqual(code, 0)
        levels = {i["level"] for c in data["chapters"] for i in c["issues"] if i["kind"] == "陈词"}
        self.assertEqual(levels, {"INFO"})

    def test_strict_promotes_warn(self):
        write_chapter(self.root, "v01_c001.md", CLICHE3)
        code, _ = run("lint.py", self.root, "--chapter", "c001", "--strict")
        self.assertEqual(code, 1, "strict 下 WARN 应升为 ERROR")

    def test_missing_chapter_returns_2(self):
        code, out = run("lint.py", self.root, "--chapter", "c099")
        self.assertEqual(code, 2)
        self.assertIn("找不到", out)


if __name__ == "__main__":
    unittest.main()
