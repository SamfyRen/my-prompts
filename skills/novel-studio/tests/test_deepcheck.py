# -*- coding: utf-8 -*-
"""L2 深查四节（2.2 批4）：FAIL 拒收、WARN 空处置视同 FAIL、旧章豁免。"""

import json
import tempfile
import unittest
from pathlib import Path

from _util import CLEAN, commit, new_project, run, set_clock, write_chapter, write_review

SECTIONS = ("连续性", "人物", "因果", "信息")


def prepared():
    d = Path(tempfile.mkdtemp()) / "p"
    new_project(d)
    write_chapter(d, "v01_c001.md", CLEAN)
    set_clock(d, "c001")
    write_review(d, "c001", CLEAN)
    rc, out = commit(d, "c001")
    assert rc == 0, out
    return d


def add_deep(d: Path, key="c001", concl="PASS", fix="—", sections=SECTIONS, row_fix=None):
    p = d / "review" / f"{key}_review.md"
    body = p.read_text(encoding="utf-8")
    out = ["", "## L2 深查", ""]
    for s in sections:
        out += [f"### {s}", "| 检查项 | 结论 | 证据 | 处置 |", "|---|---|---|---|"]
        if s == "连续性":
            rfix = row_fix if row_fix is not None else fix
            out.append(f"| 时间连续 | {concl} | “十月第九日，天未亮” | {rfix} |")
        else:
            out.append('| 知情无误 | PASS | “没留姓。” | — |')
        out.append("")
    p.write_text(body + "\n".join(out), encoding="utf-8")


class TestDeepCheck(unittest.TestCase):
    def test_all_pass_commits(self):
        d = prepared()
        add_deep(d)
        rc, out = commit(d, "c001")
        self.assertEqual(rc, 0, out)
        man = json.loads((d / "ledger" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(man["chapters"]["c001"]["revision"], 1)

    def test_missing_section_rejected(self):
        d = prepared()
        add_deep(d, sections=("连续性", "人物", "因果"))
        rc, out = commit(d, "c001")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("缺「信息」", out)

    def test_fail_rejected(self):
        d = prepared()
        add_deep(d, concl="FAIL")
        rc, out = commit(d, "c001")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("FAIL", out)

    def test_warn_without_fix_rejected(self):
        d = prepared()
        add_deep(d, concl="WARN", fix="—")
        rc, out = commit(d, "c001")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("处置留空", out)

    def test_warn_with_fix_accepted(self):
        d = prepared()
        add_deep(d, concl="WARN", row_fix="处置：改“天未亮”为“天将明”，与 c000 衔接")
        rc, out = commit(d, "c001")
        self.assertEqual(rc, 0, out)

    def test_legacy_exempt(self):
        d = prepared()
        cfgp = d / "state" / "config.json"
        cfg = json.loads(cfgp.read_text(encoding="utf-8"))
        cfg["deepcheck_from"] = "c002"
        cfgp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        add_deep(d, concl="FAIL")
        rc, out = commit(d, "c001")
        self.assertEqual(rc, 0, out)
        self.assertIn("豁免", out)

    def test_no_deepcheck_section_still_ok(self):
        d = prepared()
        write_chapter(d, "v01_c002.md", CLEAN + "\n他又来了。\n")
        set_clock(d, "c002", 8)
        body2 = CLEAN + "\n他又来了。\n"
        write_review(d, "c002", body2)
        rc, out = commit(d, "c002")
        self.assertEqual(rc, 0, out)


if __name__ == "__main__":
    unittest.main()
