# -*- coding: utf-8 -*-
"""分支实验（2.2 批2）：materialize / diff / merge / drop。"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from _util import CLEAN, commit, new_project, run, set_clock, sha, write_chapter, write_review


def read(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def prepared():
    d = Path(tempfile.mkdtemp()) / "p"
    new_project(d)
    write_chapter(d, "v01_c001.md", CLEAN)
    set_clock(d, "c001")
    write_review(d, "c001", CLEAN)
    rc, out = commit(d, "c001")
    assert rc == 0, out
    return d


def new_branch(d: Path, bid="b001", name="测试分支"):
    rc, out = run("branch.py", d, "--new", bid, "--name", name)
    assert rc == 0, out


NEW_BODY = CLEAN + "\n他把碗推到桌角，碗底磨出一声轻响。\n"


def fill_patch(d: Path, bid="b001", with_review=True, body=NEW_BODY):
    patch = d / "branches" / bid / "patch"
    (patch / "chapters").mkdir(parents=True, exist_ok=True)
    (patch / "chapters" / "v01_c001.md").write_text(body, encoding="utf-8")
    if with_review:
        (patch / "review").mkdir(parents=True, exist_ok=True)
        t = (d / "review" / "c001_review.md").read_text(encoding="utf-8")
        t = re.sub(r"正文 hash: [0-9a-f]{64}", "正文 hash: " + sha(body), t)
        (patch / "review" / "c001_review.md").write_text(t, encoding="utf-8")


class TestBranch(unittest.TestCase):
    def test_materialize_ready(self):
        d = prepared()
        new_branch(d)
        patch = d / "branches" / "b001" / "patch"
        (patch / "outline").mkdir(parents=True, exist_ok=True)
        (patch / "outline" / "chapters.md").write_text("# 章节表\n\n| 章 |\n|---|\n| c001 |\n",
                                                       encoding="utf-8")
        rc, out = run("branch.py", d, "--materialize", "b001")
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(d / "branches" / "b001" / "state.json")["status"], "ready")

    def test_merge_bumps_revision(self):
        d = prepared()
        new_branch(d)
        fill_patch(d)
        rc, out = run("branch.py", d, "--materialize", "b001")
        self.assertEqual(rc, 0, out)
        prog_before = read(d / "state" / "progress.json")["current_chapter"]
        rc2, out2 = run("branch.py", d, "--merge", "b001")
        self.assertEqual(rc2, 0, out2)
        man = read(d / "ledger" / "manifest.json")
        self.assertEqual(man["chapters"]["c001"]["revision"], 1)
        self.assertEqual(read(d / "state" / "progress.json")["current_chapter"], prog_before)
        self.assertEqual(read(d / "branches" / "b001" / "state.json")["status"], "merged")
        self.assertTrue((d / "state" / "transactions" / "merge_b001.json").exists())

    def test_merge_rollback(self):
        d = prepared()
        new_branch(d)
        fill_patch(d, with_review=False)  # 审稿 hash 不更新，merge 时 commit 必失败
        rc, out = run("branch.py", d, "--materialize", "b001")
        self.assertEqual(rc, 0, out)
        rc2, out2 = run("branch.py", d, "--merge", "b001")
        self.assertNotEqual(rc2, 0, out2)
        self.assertEqual(read(d / "branches" / "b001" / "state.json")["status"], "blocked")
        # 已提交章的 manifest hash 不应被改动
        man = read(d / "ledger" / "manifest.json")
        self.assertEqual(man["chapters"]["c001"]["hash"], sha(
            (d / "chapters" / "v01_c001.md").read_text(encoding="utf-8")))

    def test_drop_keeps_project(self):
        d = prepared()
        man_before = sha((d / "ledger" / "manifest.json").read_text(encoding="utf-8"))
        new_branch(d)
        rc, out = run("branch.py", d, "--drop", "b001")
        self.assertEqual(rc, 0, out)
        self.assertTrue((d / "branches" / "_dropped_b001").exists())
        self.assertEqual(read(d / "branches" / "_dropped_b001" / "state.json")["status"], "dropped")
        self.assertEqual(sha((d / "ledger" / "manifest.json").read_text(encoding="utf-8")), man_before)

    def test_diff_reports_lines(self):
        d = prepared()
        new_branch(d)
        fill_patch(d)
        rc, out = run("branch.py", d, "--diff", "b001")
        self.assertEqual(rc, 0, out)
        self.assertIn("chapters/v01_c001.md", out)


if __name__ == "__main__":
    unittest.main()
