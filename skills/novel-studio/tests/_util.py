# -*- coding: utf-8 -*-
"""测试共用构造器（2.1 契约）。标准库即可，不依赖 pytest。"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

CLEAN = """# 第一章 试

他推门进屋，屋里没有人。桌上有一只碗，碗里剩半碗冷粥。

他把粥端起来，看了一会儿，又放回去。

“来的人姓什么？”他问。

“没留姓。”老卒说。
"""

OMNISCIENT = """# 第一章 试

他推门进屋。

他不知道，此刻门外已经有人在等。
"""

CLICHE3 = """# 第一章 试

他仿佛看见有人在等。

她仿佛听见门响。

他仿佛又回到三年前。
"""

L2_QS = [
    "动机可推", "知情无误", "时间合理", "关系移动", "场景有变化",
    "转折有据", "悬置有效", "推进驱动链",
]


def run(script, *args):
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *[str(a) for a in args]],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def new_project(root: Path, cpv: int = 3, genre: str = "historical"):
    for sub in ("bible", "outline", "ledger", "chapters", "review", "state", "state/transactions"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    (root / "state" / "config.json").write_text(json.dumps({
        "title": "测试项目", "genre": genre, "chapter_words": 2500,
        "word_tolerance": 0.10, "chapters_per_volume": cpv,
        "metaphor_per_chars": 600, "pass_score": 75,
        "created": "2026-11-13 10:00",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    gates = {f"G{i}": {"state": "approved" if i < 4 else "not_started",
                       "kind": "hard" if i in (0, 1, 2, 3, 5) else "soft"} for i in range(8)}
    (root / "state" / "progress.json").write_text(json.dumps({
        "project": "测试项目", "phase": "production", "phase_since": "2026-11-13 10:00",
        "stage": "G4", "current_chapter": "c001",
        "gates": gates, "completed": ["c001"][:0], "updated_at": "2026-11-13 10:00",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "ledger" / "ledger.json").write_text(json.dumps({
        "meta": {"title": "测试项目", "story_clock": "元年正月"},
        "clock": [], "characters": {}, "items": {}, "locations": {},
        "genre_data": {}, "intel": [],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "ledger" / "threads.json").write_text("{}", encoding="utf-8")
    (root / "ledger" / "manifest.json").write_text('{"chapters": {}}', encoding="utf-8")
    (root / "state" / "revision_map.json").write_text('{"changes": []}', encoding="utf-8")
    return root


def write_chapter(root: Path, name: str, body: str):
    (root / "chapters" / name).write_text(body, encoding="utf-8")


def set_clock(root: Path, key: str, days: int = 7):
    p = root / "ledger" / "ledger.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["clock"] = [{"chapter": key, "cumulative_days": days}]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def write_review(root: Path, key: str, body: str, scores=None, extra_ev=None,
                 conclusions=None, drop_q=None, hash_override=None, l2_ev=None):
    """生成一份符合 2.1 解析契约的审稿报告。"""
    scores = scores or {}
    ev = extra_ev or {}
    conclusions = conclusions or {}
    l2_ev = l2_ev or {}
    lines = [f"# {key} 审稿\n", f"正文 hash: {hash_override or sha(body)}\n", "## L2 八问\n",
             "| # | 问题 | 结论 | 证据 |", "|---|---|---|---|"]
    for i, q in enumerate(L2_QS, 1):
        if drop_q == i:
            continue
        concl = conclusions.get(i, "是")
        lines.append(f'| {i} | {q} | {concl} | {l2_ev.get(i, chr(34) + "他推门进屋，屋里没有人" + chr(34))} |')
    lines += ["", "## L3 评分\n", "| 维度 | 分数 | 证据 |", "|---|---|---|"]
    dims = ["变化与目标", "转折与代价", "信息节奏", "人物与台词", "语言与语域", "钩子与悬置"]
    for d in dims:
        s = scores.get(d, 88)
        e = ev.get(d, "“桌上有一只碗，碗里剩半碗冷粥”")
        lines.append(f"| {d} | {s} | {e} |")
    (root / "review" / f"{key}_review.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def commit(root: Path, key: str, *extra):
    return run("commit_chapter.py", root, "--chapter", key, *extra)
