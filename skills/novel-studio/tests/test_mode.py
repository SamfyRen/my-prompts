# -*- coding: utf-8 -*-
"""三态机制（2.2 批1）：phase 字段、提交门、切换前置。"""

import json
import tempfile
import unittest
from pathlib import Path

from _util import CLEAN, commit, new_project, run, set_clock, write_chapter


def read(root: Path, rel: str):
    return json.loads((root / rel).read_text(encoding="utf-8"))


class TestPhase(unittest.TestCase):
    def test_default_phase_is_inception(self):
        d = Path(tempfile.mkdtemp()) / "p"
        rc, out = run("init_project.py", d, "--title", "三态测试", "--genre", "historical")
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(d, "state/progress.json")["phase"], "inception")
        self.assertEqual(read(d, "state/progress.json")["stage"], "G0")
        for rel in ("ideas/story_ideas.md", "memory/events.json", "state/revision_requests.json"):
            self.assertTrue((d / rel).exists(), rel)

    def test_commit_refused_in_inception(self):
        d = Path(tempfile.mkdtemp()) / "p"
        new_project(d)
        p = d / "state" / "progress.json"
        prog = read(d, "state/progress.json")
        prog["phase"] = "inception"
        p.write_text(json.dumps(prog, ensure_ascii=False, indent=2), encoding="utf-8")
        write_chapter(d, "v01_c001.md", CLEAN)
        set_clock(d, "c001")
        rc, out = run("commit_chapter.py", d, "--chapter", "c001")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("production", out)
        self.assertFalse((d / "ledger" / "manifest.json").read_text(encoding="utf-8").count("c001") > 0)

    def test_production_requires_gates(self):
        d = Path(tempfile.mkdtemp()) / "p"
        new_project(d)
        prog = read(d, "state/progress.json")
        prog["phase"] = "development"
        prog["gates"]["G2"]["state"] = "not_started"
        (d / "state" / "progress.json").write_text(
            json.dumps(prog, ensure_ascii=False, indent=2), encoding="utf-8")
        rc, out = run("progress.py", d, "--phase", "production")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("G2", out)

    def test_back_to_development_requires_reason(self):
        d = Path(tempfile.mkdtemp()) / "p"
        new_project(d)
        rc, out = run("progress.py", d, "--phase", "development")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("--reason", out)
        rc2, out2 = run("progress.py", d, "--phase", "development", "--reason", "改主角弧光")
        self.assertEqual(rc2, 0, out2)
        rr = read(d, "state/revision_requests.json")
        self.assertTrue(rr, "应写入一条 R3 提案")
        first = rr[sorted(rr)[0]]
        self.assertEqual(first["level"], "R3")
        self.assertEqual(first["status"], "proposed")
        self.assertEqual(first["source_quote"], "改主角弧光")

    def test_inception_cannot_touch_gates(self):
        d = Path(tempfile.mkdtemp()) / "p"
        new_project(d)
        prog = read(d, "state/progress.json")
        prog["phase"] = "inception"
        (d / "state" / "progress.json").write_text(
            json.dumps(prog, ensure_ascii=False, indent=2), encoding="utf-8")
        rc, out = run("progress.py", d, "--gate", "G4", "approved")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("inception", out)

    def test_next_refused_outside_production(self):
        d = Path(tempfile.mkdtemp()) / "p"
        new_project(d)
        prog = read(d, "state/progress.json")
        prog["phase"] = "development"
        (d / "state" / "progress.json").write_text(
            json.dumps(prog, ensure_ascii=False, indent=2), encoding="utf-8")
        rc, out = run("progress.py", d, "--next")
        self.assertNotEqual(rc, 0, out)

    def test_production_commit_still_works(self):
        """三态不应破坏 2.1 的正常提交路径。"""
        d = Path(tempfile.mkdtemp()) / "p"
        new_project(d)
        write_chapter(d, "v01_c001.md", CLEAN)
        set_clock(d, "c001")
        from _util import write_review
        write_review(d, "c001", CLEAN)
        p = d / "state" / "progress.json"
        prog = read(d, "state/progress.json")
        prog["phase"] = "production"
        p.write_text(json.dumps(prog, ensure_ascii=False, indent=2), encoding="utf-8")
        rc, out = commit(d, "c001")
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(d, "state/progress.json")["current_chapter"], "c002")


if __name__ == "__main__":
    unittest.main()
