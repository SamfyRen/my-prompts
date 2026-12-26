#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2.1 → 2.2 迁移。

做五件事，全部幂等：
  1 备份到 <项目>.backup-v22-<时间戳>
  2 progress 补 phase=production / phase_since
  3 config 补 deepcheck_from = 第一个未提交章（旧章豁免 L2 深查）
  4 建 setting_lock.json（当前设定文件 hash 视为"已批准基线"）
  5 建 memory/ events.json / inbox.json / 视图，ideas/ branches/ proposals/，revision_requests.json

用法:
    python migrate_v22.py <项目根>
    python migrate_v22.py <项目根> --no-backup --dry-run
"""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
LOCK_TARGETS = [
    "bible/world.md", "bible/research-log.md",
    "bible/characters.md", "bible/relations.md",
    "outline/spine.md", "outline/volumes.md", "outline/chapters.md",
]
DIRS = ["ideas", "ideas/proposals", "branches", "memory"]


def cno(name: str):
    m = re.search(r"c(\d+)", str(name))
    return int(m.group(1)) if m else 0


def load(p: Path, default):
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def save(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def sha(p: Path):
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="2.1 → 2.2 迁移")
    ap.add_argument("root")
    ap.add_argument("--no-backup", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    if not (root / "state" / "progress.json").exists():
        print(f"错误：{root} 不像 novel-studio 项目（缺 state/progress.json）", file=sys.stderr)
        return 2
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    acts = []

    if not args.no_backup and not args.dry_run:
        bk = root.parent / f"{root.name}.backup-v22-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        if bk.exists():
            print(f"错误：备份目录已存在 {bk}", file=sys.stderr)
            return 1
        shutil.copytree(root, bk)
        acts.append(f"备份 → {bk.name}")

    prog = load(root / "state" / "progress.json", {})
    if "phase" not in prog:
        prog["phase"] = "production"
        prog.setdefault("phase_since", prog.get("updated_at") or now)
        acts.append("progress 补 phase=production")
    if not args.dry_run:
        save(root / "state" / "progress.json", prog)

    cfg = load(root / "state" / "config.json", {})
    if "deepcheck_from" not in cfg:
        man = load(root / "ledger" / "manifest.json", {"chapters": {}}).get("chapters", {})
        done = [k for k, v in man.items() if v.get("status") != "draft"]
        nxt = f"c{max([cno(k) for k in done] or [0]) + 1:03d}"
        cfg["deepcheck_from"] = nxt if done else ""
        acts.append(f"config 补 deepcheck_from={cfg['deepcheck_from'] or '（空）'}"
                    + ("  —— 已提交章豁免 L2 深查" if done else ""))
        if not args.dry_run:
            save(root / "state" / "config.json", cfg)

    lockp = root / "state" / "setting_lock.json"
    lock = load(lockp, {})
    for rel in LOCK_TARGETS:
        f = root / rel
        if f.is_file() and rel not in lock:
            lock[rel] = {"hash": sha(f), "approved_at": now, "via": "migrate"}
    if lock and not args.dry_run:
        save(lockp, lock)
    acts.append(f"设定锁 {len(lock)} 条（当前内容视为已批准基线）")

    for d in DIRS:
        if not (root / d).exists() and not args.dry_run:
            (root / d).mkdir(parents=True, exist_ok=True)
    acts.append("建目录 " + " / ".join(DIRS))

    evp = root / "memory" / "events.json"
    if not evp.exists() and not args.dry_run:
        save(evp, {"updated_at": now, "events": {}})
        acts.append("建 memory/events.json")
    ibp = root / "memory" / "inbox.json"
    if not ibp.exists() and not args.dry_run:
        save(ibp, {"events": []})
    for name, head in {
        "l1_recent.md": "# L1 近期连续性（最近 5 章）\n\n> 迁移后为空，提交新章后跑 memory.py --sync 生成。\n",
        "l2_open.md": "# L2 关键事件（active，high / mid）\n\n- （无）\n",
    }.items():
        p = root / "memory" / name
        if not p.exists() and not args.dry_run:
            p.write_text(head, encoding="utf-8")

    rrp = root / "state" / "revision_requests.json"
    if not rrp.exists() and not args.dry_run:
        save(rrp, {})
        acts.append("建 revision_requests.json")

    for rel, head in {
        "ideas/story_ideas.md": "# 故事方向候选\n\n未定稿，不构成正式设定。\n",
        "ideas/character_ideas.md": "# 人物灵感\n\n未定稿，不构成正式设定。\n",
        "ideas/world_ideas.md": "# 世界观碎片\n\n未定稿。要进 bible/ 必须走 development 态批准。\n",
        "ideas/rejected.md": "# 已否决\n\n| 想法 | 否决理由 | 日期 |\n|---|---|---|\n",
        "branches/README.md": "# 分支\n\n一次实验一个目录，patch 只存被改文件。见 references/revision-protocol.md。\n",
    }.items():
        p = root / rel
        if not p.exists() and not args.dry_run:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(head, encoding="utf-8")

    cl = root / "state" / "changelog.md"
    if cl.exists() and not args.dry_run:
        with cl.open("a", encoding="utf-8") as f:
            f.write(f"| {now} | 全项目 | 迁移 | 升级至 2.2（三态 / R0–R4 / 五层记忆 / L2 深查）|\n")

    print("== 迁移 2.2 ==")
    for a in acts:
        print(f"  · {a}")
    if args.dry_run:
        print("（--dry-run：除备份外未写盘）")
        return 0

    r = subprocess.run([sys.executable, str(SCRIPTS / "validate.py"), str(root)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n" + (r.stdout or "").strip()[:800])
    if r.returncode != 0:
        print("迁移后自检未通过，先修再继续。")
        return 1
    print("迁移完成。下一步：python scripts/memory.py <项目> --slice 看本章该加载什么。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
