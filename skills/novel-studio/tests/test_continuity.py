# -*- coding: utf-8 -*-
"""结构一致性（validate 2.1）：状态漂移、manifest 完整性、卷号、时间线、事务、修复。"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import CLEAN, new_project, run, sha, write_chapter  # noqa: E402


class TestContinuity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = new_project(Path(self.tmp.name) / "p", cpv=3)

    def tearDown(self):
        self.tmp.cleanup()

    # ---- helpers
    def lj(self):
        return json.loads((self.root / "ledger" / "ledger.json").read_text(encoding="utf-8"))

    def sj(self, obj):
        (self.root / "ledger" / "ledger.json").write_text(
            json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

    def pj(self):
        return json.loads((self.root / "state" / "progress.json").read_text(encoding="utf-8"))

    def sj_p(self, obj):
        (self.root / "state" / "progress.json").write_text(
            json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

    def rec(self, file, hashv=None, volume="v01", status="final"):
        return {"file": file, "words": 2400, "lint_errors": 0, "lint_warns": 0,
                "review_score": 80.0, "commit_at": "2026-11-13 10:00",
                "hash": hashv or "0" * 64, "revision": 0, "volume": volume,
                "status": status,
                "review": {"scores": {}, "total": 80.0, "l2_answered": 8}}

    def write_manifest(self, chapters):
        (self.root / "ledger" / "manifest.json").write_text(
            json.dumps({"chapters": chapters}, ensure_ascii=False, indent=2), encoding="utf-8")

    def test_clean_project_passes(self):
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 0, out)

    def test_ledger_with_current_chapter_is_rejected(self):
        d = self.lj()
        d["meta"]["current_chapter"] = "c007"
        self.sj(d)
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("不允许的字段 'current_chapter'", out)

    def test_progress_with_volume_field_is_rejected(self):
        p = self.pj()
        p["current_volume"] = "v02"
        self.sj_p(p)
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("current_volume", out)

    def test_completed_without_manifest_is_drift(self):
        p = self.pj()
        p["completed"] = ["c001"]
        self.sj_p(p)
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("状态漂移", out)

    def test_manifest_without_completed_is_drift(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        self.write_manifest({"c001": self.rec("v01_c001.md", sha(CLEAN))})
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("状态漂移", out)

    def test_manifest_hash_mismatch_is_error(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        self.write_manifest({"c001": self.rec("v01_c001.md", "a" * 64)})
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("正文已被修改，hash 不符", out)

    def test_manifest_file_missing_is_error(self):
        self.write_manifest({"c001": self.rec("v01_c001.md", "b" * 64)})
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("正文不存在", out)

    def test_manifest_key_file_mismatch_is_error(self):
        write_chapter(self.root, "v01_c002.md", CLEAN)
        self.write_manifest({"c001": self.rec("v01_c002.md", sha(CLEAN))})
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("章号不一致", out)

    def test_duplicate_file_reference_is_error(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        h = sha(CLEAN)
        self.write_manifest({"c001": self.rec("v01_c001.md", h),
                             "c002": self.rec("v01_c001.md", h)})
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("重复引用", out)

    def test_draft_counted_as_completed_is_error(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        self.write_manifest({"c001": self.rec("v01_c001.md", sha(CLEAN), status="draft")})
        p = self.pj()
        p["completed"] = ["c001"]
        self.sj_p(p)
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("草稿提交，不得计入", out)

    def test_volume_mismatch_is_error(self):
        write_chapter(self.root, "v02_c004.md", CLEAN)
        self.write_manifest({"c004": self.rec("v02_c004.md", sha(CLEAN), volume="v01")})
        p = self.pj()
        p["completed"] = ["c004"]
        p["current_chapter"] = "c005"
        self.sj_p(p)
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("应为 v02", out)

    def test_missing_config_is_error(self):
        (self.root / "state" / "config.json").unlink()
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("state/config.json", out)

    def test_pending_transaction_is_error(self):
        (self.root / "state" / "transactions" / "pending.json").write_text(
            '{"chapter": "c001"}', encoding="utf-8")
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("未完成提交", out)

    def test_repair_rebuilds_progress(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        self.write_manifest({"c001": self.rec("v01_c001.md", sha(CLEAN))})
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        code2, out2 = run("validate.py", self.root, "--repair")
        self.assertIn("已修复 progress", out2)
        p = self.pj()
        self.assertEqual(p["completed"], ["c001"])
        self.assertEqual(p["current_chapter"], "c002")
        code3, out3 = run("validate.py", self.root)
        self.assertEqual(code3, 0, out3)

    def test_time_regression_is_error(self):
        d = self.lj()
        d["clock"] = [{"chapter": "c001", "cumulative_days": 10},
                      {"chapter": "c002", "cumulative_days": 4}]
        self.sj(d)
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("时间倒退", out)

    def test_uncommitted_file_is_warn_only(self):
        write_chapter(self.root, "v01_c001.md", CLEAN)
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("未提交", out)

    def test_thread_plan_before_plant_is_error(self):
        (self.root / "ledger" / "threads.json").write_text(json.dumps({
            "T01": {"type": "short", "desc": "铜符", "planted": "c010",
                    "plan_reveal": "c005", "revealed": None, "status": "open"}
        }, ensure_ascii=False), encoding="utf-8")
        code, out = run("validate.py", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("早于埋设", out)


if __name__ == "__main__":
    unittest.main()
