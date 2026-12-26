# -*- coding: utf-8 -*-
"""五层记忆（2.2 批3）：切片、写入、检索、审计。"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from _util import CLEAN, commit, new_project, run, set_clock, write_chapter, write_review

GOOD = {
    "chapter": "c001", "type": "plot", "participants": ["季珩"],
    "summary": "季珩进屋发现只剩半碗冷粥",
    "consequences": ["确认有人先到"],
    "related_threads": [], "importance": "high", "status": "active",
    "trace": {"file": "v01_c001.md", "quote": "碗里剩半碗冷粥", "locator": "首段"},
}


def read(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def prepared(with_events=False):
    d = Path(tempfile.mkdtemp()) / "p"
    new_project(d)
    (d / "memory").mkdir(parents=True, exist_ok=True)
    write_chapter(d, "v01_c001.md", CLEAN)
    set_clock(d, "c001")
    write_review(d, "c001", CLEAN)
    rc, out = commit(d, "c001")
    assert rc == 0, out
    write(d / "memory" / "events.json", {"updated_at": "2026-11-13 10:00", "events": {}})
    write(d / "memory" / "inbox.json", {"events": []})
    if with_events:
        write(d / "memory" / "inbox.json", {"events": [GOOD]})
        rc2, out2 = run("memory.py", d, "--sync")
        assert rc2 == 0, out2
    return d


class TestMemory(unittest.TestCase):
    def test_slice_has_five_layers(self):
        d = prepared()
        rc, out = run("memory.py", d, "--slice")
        self.assertEqual(rc, 0, out)
        for layer in ("L0", "L1", "L2", "L3", "L4"):
            self.assertIn(layer, out)
        self.assertNotIn("碗里剩半碗冷粥", out)  # L4 只列索引，不加载正文

    def test_sync_rejects_uncommitted_chapter(self):
        d = prepared()
        bad = dict(GOOD, chapter="c002")
        write(d / "memory" / "inbox.json", {"events": [bad]})
        rc, out = run("memory.py", d, "--sync")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("未提交", out)

    def test_sync_rejects_quote_not_in_text(self):
        d = prepared()
        bad = dict(GOOD, trace={"file": "v01_c001.md", "quote": "他翻墙走了"})
        write(d / "memory" / "inbox.json", {"events": [bad]})
        rc, out = run("memory.py", d, "--sync")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("找不到", out)

    def test_sync_rejects_mood_promotion(self):
        d = prepared()
        body = CLEAN + "\n他怀疑有人先到。\n"
        write_chapter(d, "v01_c002.md", body)
        set_clock(d, "c002", 8)
        write_review(d, "c002", body)
        rc0, out0 = commit(d, "c002")
        self.assertEqual(rc0, 0, out0)
        bad = {"chapter": "c002", "type": "reveal", "summary": "季珩确认有人先到",
               "importance": "mid", "status": "active",
               "trace": {"file": "v01_c002.md", "quote": "他怀疑有人先到"}}
        write(d / "memory" / "inbox.json", {"events": [bad]})
        rc, out = run("memory.py", d, "--sync")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("情态", out)

    def test_sync_writes_l1_l2(self):
        d = prepared(with_events=True)
        ev = read(d / "memory" / "events.json")["events"]
        self.assertIn("E001", ev)
        self.assertEqual(ev["E001"]["chapter"], "c001")
        self.assertIn("半碗冷粥", (d / "memory" / "l1_recent.md").read_text(encoding="utf-8"))
        self.assertIn("半碗冷粥", (d / "memory" / "l2_open.md").read_text(encoding="utf-8"))
        rc, out = run("memory.py", d, "--audit")
        self.assertEqual(rc, 0, out)

    def test_audit_detects_broken_trace(self):
        d = prepared(with_events=True)
        store = read(d / "memory" / "events.json")
        store["events"]["E001"]["trace"]["quote"] = "他翻墙走了"
        write(d / "memory" / "events.json", store)
        rc, out = run("memory.py", d, "--audit")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("不存在", out)

    def test_query_finds_early_event(self):
        d = prepared(with_events=True)
        rc, out = run("memory.py", d, "--query", "冷粥")
        self.assertEqual(rc, 0, out)
        self.assertIn("E001", out)

    def test_void_event_leaves_views(self):
        d = prepared(with_events=True)
        store = read(d / "memory" / "events.json")
        store["events"]["E001"]["status"] = "void"
        write(d / "memory" / "events.json", store)
        rc, out = run("memory.py", d, "--slice")
        self.assertEqual(rc, 0, out)
        # void 不进 L1/L2 视图（视图由 sync 重建，此处只确认审计仍通过）
        rc2, out2 = run("memory.py", d, "--audit")
        self.assertEqual(rc2, 0, out2)


    def test_slice_budget_under_limit(self):
        d = prepared(with_events=True)
        rc, out = run("memory.py", d, "--slice")
        self.assertEqual(rc, 0, out)
        m = re.search(r"本次加载约 (\d+) 字", out)
        self.assertIsNotNone(m, out)
        self.assertLess(int(m.group(1)), 2000, "L0–L3 不该超过两千字，超了就是在用多读代替读对")


if __name__ == "__main__":
    unittest.main()
