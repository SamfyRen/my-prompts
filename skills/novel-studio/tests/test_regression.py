# -*- coding: utf-8 -*-
"""回归场景（对应 regression/cases.md 的 R1–R10）。"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _util as U  # noqa: E402

SPEC = json.loads((Path(__file__).resolve().parent / "fixtures" / "historical" / "project.json")
                  .read_text(encoding="utf-8"))


def body_for(headline, extra=""):
    base = U.CLEAN.replace("第一章 试", headline)
    return base + ("\n" + extra + "\n" if extra else "")


class RegressionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = U.new_project(Path(self.tmp.name) / "p",
                                  cpv=SPEC["chapters_per_volume"], genre=SPEC["genre"])

    def tearDown(self):
        self.tmp.cleanup()

    def _commit_chain(self, n):
        for i in range(1, n + 1):
            spec = SPEC["chapters"][i - 1]
            body = body_for(spec["headline"])
            U.write_chapter(self.root, spec["file"], body)
            U.set_clock(self.root, spec["key"], days=7 + i)
            U.write_review(self.root, spec["key"], body)
            rc, out = U.commit(self.root, spec["key"])
            self.assertEqual(rc, 0, out)
        return json.loads((self.root / "ledger" / "manifest.json").read_text(encoding="utf-8"))

    def test_r1_baseline_two_chapters(self):
        man = self._commit_chain(2)
        self.assertEqual(len(man["chapters"]), 2)
        self.assertEqual({v["status"] for v in man["chapters"].values()}, {"final"})
        rc, out = U.run("validate.py", self.root)
        self.assertEqual(rc, 0, out)

    def test_r4_volume_rolls_to_v02(self):
        man = self._commit_chain(4)
        self.assertEqual(man["chapters"]["c003"]["volume"], "v01")
        self.assertEqual(man["chapters"]["c004"]["volume"], "v02",
                         "cpv=3 时第 4 章必须落在第二卷")

    def test_r2_dead_in_memory_is_warn_only(self):
        d = json.loads((self.root / "ledger" / "ledger.json").read_text(encoding="utf-8"))
        d["characters"] = {SPEC["dead_character"]: {"status": "dead", "last_seen": "c001"}}
        (self.root / "ledger" / "ledger.json").write_text(
            json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        U.write_chapter(self.root, "v01_c001.md",
                        body_for("第一章 回忆", "三年前，老卒还活着，蹲在檐下数雪。"))
        rc, out = U.run("lint.py", self.root, "--chapter", "c001")
        self.assertEqual(rc, 0, out)
        self.assertIn("WARN", out)
        self.assertIn("确认是否为回忆/传闻", out)

    def test_r3_dead_onstage_not_hard_error(self):
        d = json.loads((self.root / "ledger" / "ledger.json").read_text(encoding="utf-8"))
        d["characters"] = {SPEC["dead_character"]: {"status": "dead", "last_seen": "c001"}}
        (self.root / "ledger" / "ledger.json").write_text(
            json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        U.write_chapter(self.root, "v01_c001.md",
                        body_for("第一章 出场", "老卒站在廊下，递过一盏茶。"))
        rc, out = U.run("lint.py", self.root, "--chapter", "c001")
        self.assertEqual(rc, 0, "死者出场是语义问题，L1 不得判死")
        rc2, out2 = U.run("validate.py", self.root)
        self.assertEqual(rc2, 0, out2)

    def test_r9_assemble_marks_gap_as_draft(self):
        U.write_chapter(self.root, "v01_c001.md", body_for("第一章 基线"))
        U.write_chapter(self.root, "v01_c003.md", body_for("第三章 基线"))
        rc, out = U.run("assemble.py", self.root, "--out", "draft.md", "--allow-gaps")
        self.assertEqual(rc, 0, out)
        head = (self.root / "draft.md").read_text(encoding="utf-8").splitlines()[0]
        self.assertIn("草稿·含缺章", head)
        self.assertIn("不得作为正式交付", head)

    def test_r9_gap_without_flag_aborts(self):
        U.write_chapter(self.root, "v01_c001.md", body_for("第一章 基线"))
        U.write_chapter(self.root, "v01_c003.md", body_for("第三章 基线"))
        rc, out = U.run("assemble.py", self.root, "--out", "draft.md")
        self.assertEqual(rc, 1)
        self.assertIn("已中止", out)
        self.assertFalse((self.root / "draft.md").exists())

    def test_r10_draft_then_next_refused(self):
        body = body_for("第一章 草稿")
        U.write_chapter(self.root, "v01_c001.md", body)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", body)
        rc, out = U.commit(self.root, "c001", "--draft")
        self.assertEqual(rc, 0, out)
        rc2, out2 = U.run("progress.py", self.root, "--next")
        self.assertEqual(rc2, 1, out2)
        self.assertIn("草稿提交", out2)

    def test_r7_edit_after_commit_detected(self):
        self._commit_chain(1)
        p = self.root / "chapters" / "v01_c001.md"
        p.write_text(p.read_text(encoding="utf-8") + "\n他改了这句话。\n", encoding="utf-8")
        rc, out = U.run("validate.py", self.root)
        self.assertEqual(rc, 1)
        self.assertIn("hash 不符", out)


    def test_r11_memory_rejects_uncommitted(self):
        m = self.root / "memory"
        m.mkdir(parents=True, exist_ok=True)
        (m / "events.json").write_text('{"updated_at": "2026-11-13 10:00", "events": {}}',
                                       encoding="utf-8")
        U.write_chapter(self.root, "v01_c002.md", body_for("第二章 未提交"))
        (m / "inbox.json").write_text(json.dumps({"events": [{
            "chapter": "c002", "type": "plot", "summary": "草稿情节不得进记忆",
            "importance": "mid", "status": "active",
            "trace": {"file": "v01_c002.md", "quote": "碗里剩半碗冷粥"}}]}, ensure_ascii=False),
            encoding="utf-8")
        rc, out = U.run("memory.py", self.root, "--sync")
        self.assertEqual(rc, 1, out)
        self.assertIn("未提交", out)
        self.assertFalse(json.loads((m / "events.json").read_text(encoding="utf-8"))["events"])

    def test_r12_branch_merge_keeps_project_valid(self):
        self._commit_chain(1)
        rc0, out0 = U.run("branch.py", self.root, "--new", "b001", "--name", "回归分支")
        self.assertEqual(rc0, 0, out0)
        patch = self.root / "branches" / "b001" / "patch"
        (patch / "outline").mkdir(parents=True, exist_ok=True)
        (patch / "outline" / "chapters.md").write_text("# 章节表\n\n| 章 |\n|---|\n| c001 |\n",
                                                       encoding="utf-8")
        rc1, out1 = U.run("branch.py", self.root, "--materialize", "b001")
        self.assertEqual(rc1, 0, out1)
        rc2, out2 = U.run("branch.py", self.root, "--merge", "b001")
        self.assertEqual(rc2, 0, out2)
        rc3, out3 = U.run("validate.py", self.root)
        self.assertEqual(rc3, 0, out3)
        self.assertTrue((self.root / "state" / "transactions" / "merge_b001.json").exists())


if __name__ == "__main__":
    unittest.main()
