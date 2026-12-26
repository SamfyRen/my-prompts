# -*- coding: utf-8 -*-
"""章节提交门禁与两阶段事务（2.1 新增）。"""

import json
import tempfile
import unittest
from pathlib import Path

import _util as U


class CommitGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = U.new_project(Path(self.tmp.name) / "p")

    def tearDown(self):
        self.tmp.cleanup()

    def _manifest(self):
        return json.loads((self.root / "ledger" / "manifest.json").read_text(encoding="utf-8"))

    def _progress(self):
        return json.loads((self.root / "state" / "progress.json").read_text(encoding="utf-8"))

    def test_commit_success(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN)
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 0, out)
        rec = self._manifest()["chapters"]["c001"]
        self.assertEqual(rec["status"], "final")
        self.assertEqual(rec["revision"], 0)
        self.assertEqual(rec["hash"], U.sha(U.CLEAN))
        self.assertEqual(rec["volume"], "v01")
        self.assertAlmostEqual(rec["review"]["total"], 88.0, places=1)
        prog = self._progress()
        self.assertEqual(prog["completed"], ["c001"])
        self.assertEqual(prog["current_chapter"], "c002")
        self.assertFalse((self.root / "state" / "transactions" / "pending.json").exists())

    def test_commit_rejects_without_review(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 1)
        self.assertIn("审稿报告缺失", out)
        self.assertNotIn("c001", self._manifest()["chapters"])

    def test_commit_rejects_hash_mismatch(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN, hash_override="0" * 64)
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 1)
        self.assertIn("hash 与当前正文不一致", out)

    def test_commit_rejects_l2_missing(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN, drop_q=3)
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 1)
        self.assertIn("L2 第 3 问缺失", out)

    def test_commit_rejects_unhandled_negative(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN, conclusions={2: "否"})
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 1)
        self.assertIn("未给处置", out)

    def test_commit_accepts_handled_negative(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN, conclusions={2: "否"},
                       l2_ev={2: "处置：删去老卒的知情台词，改为他只见车辙"})
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 0, out)

    def test_commit_rejects_l3_without_evidence(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN, extra_ev={"信息节奏": "好"})
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 1)
        self.assertIn("缺少正文证据", out)

    def test_commit_rejects_low_score(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN,
                       scores={d: 60 for d in
                               ["变化与目标", "转折与代价", "信息节奏", "人物与台词", "语言与语域", "钩子与悬置"]})
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 1)
        self.assertIn("L3 总分 60.0", out)

    def test_commit_rejects_unapproved_gate(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN)
        p = self.root / "state" / "progress.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["gates"]["G3"]["state"] = "awaiting_review"
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 1)
        self.assertIn("硬门禁 G3 未 approved", out)

    def test_commit_requires_ledger_clock(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.write_review(self.root, "c001", U.CLEAN)
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 1)
        self.assertIn("ledger.clock 未记录", out)

    def test_draft_does_not_complete(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN)
        rc, out = U.commit(self.root, "c001", "--draft")
        self.assertEqual(rc, 0, out)
        rec = self._manifest()["chapters"]["c001"]
        self.assertEqual(rec["status"], "draft")
        prog = self._progress()
        self.assertEqual(prog["completed"], [])
        self.assertEqual(prog["current_chapter"], "c001")

    def test_commit_forbidden_on_uncommitted_tx(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        U.set_clock(self.root, "c001")
        U.write_review(self.root, "c001", U.CLEAN)
        (self.root / "state" / "transactions" / "pending.json").write_text(
            '{"chapter": "c001", "hash": "x"}', encoding="utf-8")
        rc, out = U.commit(self.root, "c001")
        self.assertEqual(rc, 1)
        self.assertIn("未完成事务", out)

    def test_recover_backfills_progress(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        h = U.sha(U.CLEAN)
        man = {"chapters": {"c001": {
            "file": "v01_c001.md", "words": 70, "lint_errors": 0, "lint_warns": 0,
            "review_score": 88.0, "commit_at": "2026-11-13 10:00", "hash": h,
            "revision": 0, "volume": "v01", "status": "final",
            "review": {"scores": {}, "total": 88.0, "l2_answered": 8}}}}
        (self.root / "ledger" / "manifest.json").write_text(
            json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        prog = self._progress()
        after = json.loads(json.dumps(prog))
        after["completed"] = ["c001"]
        after["current_chapter"] = "c002"
        pend = {"chapter": "c001", "hash": h, "draft": False, "at": "2026-11-13 10:00",
                "manifest_after": man, "progress_after": after, "progress_before": prog}
        (self.root / "state" / "transactions" / "pending.json").write_text(
            json.dumps(pend, ensure_ascii=False, indent=2), encoding="utf-8")

        rc, out = U.run("commit_chapter.py", self.root, "--recover")
        self.assertEqual(rc, 0, out)
        self.assertIn("补写 progress", out)
        p2 = self._progress()
        self.assertEqual(p2["completed"], ["c001"])
        self.assertEqual(p2["current_chapter"], "c002")
        self.assertFalse((self.root / "state" / "transactions" / "pending.json").exists())
        hist = (self.root / "state" / "transactions" / "history.jsonl").read_text(encoding="utf-8")
        self.assertIn("recover", hist)

    def test_hash_command(self):
        U.write_chapter(self.root, "v01_c001.md", U.CLEAN)
        rc, out = U.run("commit_chapter.py", self.root, "--hash", "c001")
        self.assertEqual(rc, 0)
        self.assertEqual(out.strip(), U.sha(U.CLEAN))


class VolumeTest(unittest.TestCase):
    def test_volume_rolls_over_after_cpv(self):
        with tempfile.TemporaryDirectory() as td:
            root = U.new_project(Path(td) / "p", cpv=3)
            for i, name in enumerate(["c001", "c002", "c003", "c004"], 1):
                body = U.CLEAN.replace("第一章", f"第{i}章")
                U.write_chapter(root, f"v0{(i - 1) // 3 + 1}_c{i:03d}.md", body)
                U.set_clock(root, f"c{i:03d}", days=7 + i)
                U.write_review(root, f"c{i:03d}", body)
                rc, out = U.commit(root, f"c{i:03d}")
                self.assertEqual(rc, 0, out)
            man = json.loads((root / "ledger" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(man["chapters"]["c003"]["volume"], "v01")
            self.assertEqual(man["chapters"]["c004"]["volume"], "v02")


if __name__ == "__main__":
    unittest.main()
