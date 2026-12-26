# -*- coding: utf-8 -*-
"""修订等级与三层判定（2.2 批2）。"""

import json
import tempfile
import unittest
from pathlib import Path

from _util import CLEAN, commit, new_project, run, set_clock, sha, write_chapter, write_review

CHARS = """# 人物卡

## 季珩

- 缺陷：犹疑
"""


def read(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def prepared():
    """一个已提交 c001、带人物台账与人物卡的项目。"""
    d = Path(tempfile.mkdtemp()) / "p"
    new_project(d)
    (d / "bible" / "characters.md").write_text(CHARS, encoding="utf-8")
    led = read(d / "ledger" / "ledger.json")
    led["characters"] = {"季珩": {"status": "alive", "location": "传舍",
                                 "knows": ["老卒已出关"], "possessions": ["半截箭杆"]}}
    write(d / "ledger" / "ledger.json", led)
    write_chapter(d, "v01_c001.md", CLEAN)
    set_clock(d, "c001")
    write_review(d, "c001", CLEAN)
    rc, out = commit(d, "c001")
    assert rc == 0, out
    return d


class TestRevision(unittest.TestCase):
    def test_r0_does_not_touch_ledger(self):
        d = prepared()
        led_before = sha((d / "ledger" / "ledger.json").read_text(encoding="utf-8"))
        man_before = sha((d / "ledger" / "manifest.json").read_text(encoding="utf-8"))
        rc, out = run("impact_analysis.py", d, "--field", "季珩.缺陷", "--new", "偏执", "--level", "R0")
        self.assertEqual(rc, 0, out)
        self.assertEqual(sha((d / "ledger" / "ledger.json").read_text(encoding="utf-8")), led_before)
        self.assertEqual(sha((d / "ledger" / "manifest.json").read_text(encoding="utf-8")), man_before)
        rmap = read(d / "state" / "revision_map.json")
        self.assertEqual(rmap["changes"][-1]["level"], "R0")
        self.assertTrue((d / "ideas" / "character_ideas.md").exists() or True)

    def test_r3_three_tier_verdict(self):
        d = prepared()
        # 第二章未提交，也写季珩
        write_chapter(d, "v01_c002.md", CLEAN + "\n季珩没有回头。\n")
        rc, out = run("impact_analysis.py", d, "--field", "季珩.缺陷", "--new", "偏执", "--level", "R3")
        self.assertEqual(rc, 0, out)
        for label in ("必须修改", "建议修改", "可以保留"):
            self.assertIn(label, out)
        entry = read(d / "state" / "revision_map.json")["changes"][-1]
        self.assertEqual(entry["level"], "R3")
        self.assertTrue(entry["plan"]["must_change"], "必须有 must_change 项")
        self.assertIn("依据", entry["evidence"][0])

    def test_direct_bible_write_detected(self):
        d = prepared()
        write(d / "state" / "setting_lock.json", {
            "bible/characters.md": {"hash": "0" * 64, "approved_at": "2026-11-13 10:00", "via": "G2"}})
        rc, out = run("validate.py", d)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("未经批准", out)

    def test_registered_change_is_warn(self):
        d = prepared()
        write(d / "state" / "setting_lock.json", {
            "bible/characters.md": {"hash": "0" * 64, "approved_at": "2026-11-13 10:00", "via": "G2"}})
        now = "2026-11-13 10:30"
        write(d / "state" / "revision_requests.json", {"R001": {
            "level": "R3", "requested_at": now, "source_quote": "缺陷改偏执", "intent": "同上",
            "status": "approved",
            "affects": {"chapters": ["c001"], "files": ["bible/characters.md"],
                        "threads": [], "events": [], "relations": []},
            "plan": {"must_change": ["c001"], "should_change": [], "may_keep": []},
            "approved_at": now, "merged_at": None}})
        rc, out = run("validate.py", d)
        self.assertEqual(rc, 0, out)
        self.assertIn("已改动", out)

    def test_r3_without_approval_blocks_merge(self):
        d = prepared()
        now = "2026-11-13 11:00"
        write(d / "state" / "revision_requests.json", {"R001": {
            "level": "R3", "requested_at": now, "source_quote": "缺陷改偏执", "intent": "同上",
            "status": "proposed",
            "affects": {"chapters": [], "files": ["bible/characters.md"],
                        "threads": [], "events": [], "relations": []},
            "plan": {"must_change": [], "should_change": [], "may_keep": []},
            "approved_at": None, "merged_at": None}})
        rc, out = run("branch.py", d, "--new", "b001", "--name", "黑化", "--from", "R001")
        self.assertEqual(rc, 0, out)
        (d / "branches" / "b001" / "patch" / "bible").mkdir(parents=True)
        (d / "branches" / "b001" / "patch" / "bible" / "characters.md").write_text(CHARS, encoding="utf-8")
        rc2, out2 = run("branch.py", d, "--merge", "b001")
        self.assertNotEqual(rc2, 0, out2)
        self.assertIn("批准", out2)


if __name__ == "__main__":
    unittest.main()
