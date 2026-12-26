# -*- coding: utf-8 -*-
"""门禁前置校验与唯一进度入口（2.1）。"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _util import new_project, run  # noqa: E402

SPINE = """# 主线

一句话主线：他为了拿回父亲的遗稿，必须进史馆，但少监每一次调令都让代价更高。
结局形态：他公开遗稿，自己被除名。

## 故事动力七问

1. 主角为什么非做这件事不可：遗稿只有他能读懂
2. 什么都不做会怎样：三年后史馆焚毁，遗稿成灰
3. 谁在主动推动冲突：秘书监少监要销毁旧档
4. 对手如何反制：调他去看管库房，切断他与旧档的接触
5. 每次成功如何改变下一次冲突：他拿回一卷，就被记一次名字
6. 中段如何产生新问题：他发现父亲是叛臣
7. 结局如何由人物选择导出：他选择公开而非私藏
"""


def manifest_with(c001_status="final", volume="v01"):
    return {"chapters": {"c001": {
        "file": "v01_c001.md", "words": 2400, "lint_errors": 0, "lint_warns": 0,
        "review_score": 80.0, "commit_at": "2026-11-13 10:00",
        "hash": "0" * 64, "revision": 0, "volume": volume, "status": c001_status,
        "review": {"scores": {}, "total": 80.0, "l2_answered": 8}}}}


class TestProgress(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = new_project(Path(self.tmp.name) / "p", cpv=2)
        self.pp = self.root / "state" / "progress.json"

    def tearDown(self):
        self.tmp.cleanup()

    def prog(self):
        return json.loads(self.pp.read_text(encoding="utf-8"))

    def set_prog(self, **kw):
        p = self.prog()
        p.update(kw)
        self.pp.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")

    def write_materials(self):
        (self.root / "outline").mkdir(parents=True, exist_ok=True)
        (self.root / "outline" / "spine.md").write_text(SPINE, encoding="utf-8")
        (self.root / "outline" / "volumes.md").write_text(
            "# 分卷\n\n卷 1｜鹿鸣\n驱动链：设局→施压→反制→换筹码\n", encoding="utf-8")

    def test_next_refuses_without_commit(self):
        code, out = run("progress.py", self.root, "--next")
        self.assertEqual(code, 1, out)
        self.assertIn("无提交记录", out)
        self.assertIn("commit_chapter.py", out)
        self.assertEqual(self.prog()["current_chapter"], "c001", "拒绝时不得改动进度")

    def test_next_is_readonly(self):
        (self.root / "ledger" / "manifest.json").write_text(
            json.dumps(manifest_with(), ensure_ascii=False), encoding="utf-8")
        code, out = run("progress.py", self.root, "--next")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.prog()["current_chapter"], "c001",
                         "--next 不再写进度，推进由提交负责")

    def test_draft_commit_blocks_next(self):
        (self.root / "ledger" / "manifest.json").write_text(
            json.dumps(manifest_with(c001_status="draft"), ensure_ascii=False), encoding="utf-8")
        code, out = run("progress.py", self.root, "--next")
        self.assertEqual(code, 1)
        self.assertIn("只是草稿提交", out)

    def test_volume_is_derived_not_stored(self):
        self.set_prog(current_chapter="c003")
        code, out = run("progress.py", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("v02", out, "cpv=2 时 c003 应落在第二卷")
        self.assertNotIn("current_volume", json.dumps(self.prog()))

    def test_gate_approve_requires_materials(self):
        self.set_prog()
        p = self.prog()
        p["gates"]["G3"]["state"] = "in_progress"
        self.pp.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
        code, out = run("progress.py", self.root, "--gate", "G3", "approved")
        self.assertEqual(code, 1, out)
        self.assertIn("spine.md", out)

    def test_gate_approve_with_materials(self):
        self.write_materials()
        p = self.prog()
        p["gates"]["G3"]["state"] = "in_progress"
        self.pp.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
        code, out = run("progress.py", self.root, "--gate", "G3", "approved")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.prog()["gates"]["G3"]["state"], "approved")
        self.assertEqual(self.prog()["gates"]["G3"]["kind"], "hard")

    def test_gate_approve_blocks_on_prereq(self):
        p = self.prog()
        p["gates"]["G1"]["state"] = "awaiting_review"
        self.pp.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
        code, out = run("progress.py", self.root, "--gate", "G2", "approved")
        self.assertEqual(code, 1, out)
        self.assertIn("前置门禁 G1", out)

    def test_set_stage_blocks_unjumped(self):
        p = self.prog()
        p["gates"]["G2"]["state"] = "in_progress"
        self.pp.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
        code, out = run("progress.py", self.root, "--set-stage", "G4")
        self.assertEqual(code, 1, out)
        self.assertIn("G2", out)

    def test_set_stage_ok_when_hard_gates_approved(self):
        code, out = run("progress.py", self.root, "--set-stage", "G4")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.prog()["stage"], "G4")

    def test_invalid_gate_state_rejected(self):
        code, out = run("progress.py", self.root, "--gate", "G3", "done")
        self.assertEqual(code, 2)
        self.assertIn("状态必须是", out)


if __name__ == "__main__":
    unittest.main()
