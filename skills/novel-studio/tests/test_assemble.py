# -*- coding: utf-8 -*-
"""合稿完整性测试。"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import CLEAN, new_project, run, write_chapter  # noqa: E402


class TestAssemble(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = new_project(Path(self.tmp.name) / "p")
        self.out = self.root / "合稿.md"

    def tearDown(self):
        self.tmp.cleanup()

    def test_gap_blocks_export(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        write_chapter(self.root, "v01_c003.md", CLEAN)
        code, out = run("assemble.py", self.root, "--out", self.out)
        self.assertEqual(code, 1, out)
        self.assertIn("缺章", out)
        self.assertFalse(self.out.exists(), "缺章时不应产出合稿")

    def test_allow_gaps_exports_with_warning(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        write_chapter(self.root, "v01_c003.md", CLEAN)
        code, out = run("assemble.py", self.root, "--out", self.out, "--allow-gaps")
        self.assertEqual(code, 0, out)
        self.assertIn("缺章", out)
        self.assertTrue(self.out.exists())

    def test_complete_export(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        write_chapter(self.root, "v01_c002.md", CLEAN)
        code, out = run("assemble.py", self.root, "--out", self.out)
        self.assertEqual(code, 0, out)
        text = self.out.read_text(encoding="utf-8")
        self.assertIn("第一章 试", text)
        self.assertEqual(text.count("第一章 试"), 2)

    def test_uncommitted_is_reported(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        write_chapter(self.root, "v01_c002.md", CLEAN)
        code, out = run("assemble.py", self.root, "--out", self.out)
        self.assertEqual(code, 0, "未提交是警告，不阻断草稿导出")
        self.assertIn("未提交", out)
        self.assertTrue(self.out.exists())


if __name__ == "__main__":
    unittest.main()
