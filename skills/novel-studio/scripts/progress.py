#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""进度查看、门禁管理、三态切换（2.2）。

2.1 的关键变化：
  - 进度推进只由 commit_chapter.py 负责。本脚本不再写 current_chapter，--next 只做检查。
  - 卷号不存储，由 current_chapter + config.chapters_per_volume 推导。
  - 批准门禁前校验前置门禁与材料是否齐备（缺材料不得 approved）。
  - 阶段跳转同样校验前置。

2.2 新增三态（写入 progress.phase，不另建文件）：
  - inception（创意探索）：不写 ledger、不批门禁、不跑 commit；素材进 ideas/。
  - development（项目定型）：走 G0–G3，门禁需材料齐备。
  - production（工业化）：唯一可提交正文的态；进入需 G0–G3 全 approved。
  - production → inception 禁止；production → development 须 --reason（写一条 R3 提案）。

用法:
    python progress.py <项目根>
    python progress.py <项目根> --next            # 只检查，不推进
    python progress.py <项目根> --gate G3 approved
    python progress.py <项目根> --set-stage G4
    python progress.py <项目根> --phase development
    python progress.py <项目根> --phase production
    python progress.py <项目根> --phase development --reason "改主角弧光"
"""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

HARD = {"G0", "G1", "G2", "G3", "G5"}
# 门禁批准时对哪些设定文件上锁（2.2）：之后改动必须能在 revision_requests 找到出处
LOCKED = {
    "G1": ["bible/world.md", "bible/research-log.md"],
    "G2": ["bible/characters.md", "bible/relations.md"],
    "G3": ["outline/spine.md", "outline/volumes.md", "outline/chapters.md"],
}
STATES = ["not_started", "in_progress", "awaiting_review", "approved", "revision_required", "blocked"]
ORDER = {"G0": 0, "G1": 1, "G2": 2, "G3": 3, "G4": 4, "G5": 5, "G6": 6, "G7": 7}
PREREQ = {"G1": ["G0"], "G2": ["G1"], "G3": ["G2"], "G4": ["G3"], "G5": ["G3"], "G6": ["G5"], "G7": ["G6"]}
PHASES = ["inception", "development", "production"]


def cno(name: str):
    m = re.search(r"c(\d+)", str(name))
    return int(m.group(1)) if m else None


def vol_of(n: int, cpv: int) -> str:
    return f"v{(n - 1) // cpv + 1:02d}"


def load_json(p: Path, default=None):
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def save_json(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)


def clean(s: str) -> str:
    return re.sub(r"[_\s—\-]", "", s or "")


def field_filled(path: Path, keywords, min_len=2) -> list:
    """条目是否已填。接受两种写法：
       ① `关键词：值`（可带 - / 1. 前缀）
       ② 小节标题 `## 关键词` + 下一段正文
    占位下划线视为空。
    """
    if not path.is_file():
        return [f"缺少文件 {path.name}"]
    text = path.read_text(encoding="utf-8")
    missing = []
    for kw in keywords:
        m = re.search(rf"^\s*(?:[-|]|\d+[.、])?\s*{re.escape(kw)}\s*[:：]\s*(.*)$", text, flags=re.M)
        if m and len(clean(m.group(1))) >= min_len:
            continue
        m2 = re.search(rf"^#{{1,6}}[^\n]*{re.escape(kw)}[^\n]*\n+([\s\S]+?)(?=\n#{{1,6}}|\Z)",
                       text, flags=re.M)
        if m2 and len(clean(m2.group(1))) >= min_len:
            continue
        missing.append(f"{path.name}「{kw}」为空或缺失")
    return missing


def material_check(gate: str, root: Path):
    if gate == "G0":
        return field_filled(root / "00_factory.md", ["核心卖点", "语域", "更新节奏"])
    if gate == "G1":
        return field_filled(root / "bible" / "world.md",
                            ["时代锚点", "权力链条", "信息速度", "钱与粮", "禁忌"])
    if gate == "G2":
        out = field_filled(root / "bible" / "characters.md",
                           ["表层欲望", "深层欲望", "缺陷", "秘密", "弧光", "台词指纹", "底线"])
        if (root / "bible" / "relations.md").is_file() and \
                len(re.findall(r"^\|", (root / "bible" / "relations.md").read_text(encoding="utf-8"), flags=re.M)) < 4:
            out.append("relations.md 关系矩阵为空")
        return out
    if gate == "G3":
        sp = root / "outline" / "spine.md"
        out = field_filled(sp, ["一句话主线", "结局形态"])
        if sp.is_file():
            text = sp.read_text(encoding="utf-8")
            for i in range(1, 8):
                m = re.search(rf"^\s*{i}[.、]\s*[^：:]*[:：]\s*(.*)$", text, flags=re.M)
                if not m or len(re.sub(r"[_\s—\-]", "", m.group(1))) < 2:
                    out.append(f"spine.md 故事动力第 {i} 问为空")
        else:
            out.append("缺少 spine.md")
        vm = root / "outline" / "volumes.md"
        if vm.is_file():
            if "驱动链" not in vm.read_text(encoding="utf-8"):
                out.append("volumes.md 缺少驱动链")
        else:
            out.append("缺少 volumes.md")
        return out
    if gate == "G5":
        rd = root / "review"
        if not rd.is_dir() or not list(rd.glob("v*_report.md")):
            return ["缺少卷末体检报告 review/vXX_report.md"]
        return []
    return []


def log_change(root: Path, line: str):
    p = root / "state" / "changelog.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")


def new_request(root: Path, reason: str, phase_note: str):
    """production → development 时落一条 R3 提案，保证改动有出处。"""
    p = root / "state" / "revision_requests.json"
    data = load_json(p, {})
    if not isinstance(data, dict):
        data = {}
    nums = [int(k[1:]) for k in data if re.fullmatch(r"R\d{3}", str(k))]
    rid = f"R{(max(nums) + 1 if nums else 1):03d}"
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    data[rid] = {
        "level": "R3",
        "requested_at": now,
        "source_quote": reason,
        "intent": reason,
        "status": "proposed",
        "affects": {"chapters": [], "files": [], "threads": [], "events": [], "relations": []},
        "plan": {"must_change": [], "should_change": [], "may_keep": []},
        "approved_at": None,
        "merged_at": None,
        "note": phase_note,
    }
    save_json(p, data)
    return rid


def main() -> int:
    ap = argparse.ArgumentParser(description="进度与门禁（2.2）")
    ap.add_argument("root")
    ap.add_argument("--next", action="store_true", help="只检查能否进入下一章，不写文件")
    ap.add_argument("--gate", nargs=2, metavar=("GATE", "STATE"))
    ap.add_argument("--set-stage")
    ap.add_argument("--phase", choices=PHASES, help="切换工作态")
    ap.add_argument("--reason", help="退回 development 时必填，写入 revision_requests")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    cfg = load_json(root / "state" / "config.json")
    prog = load_json(root / "state" / "progress.json")
    if cfg is None or prog is None:
        print("错误：缺少 state/config.json 或 state/progress.json", file=sys.stderr)
        return 2
    cpv = cfg["chapters_per_volume"]
    cur = prog.get("current_chapter", "c001")
    n = cno(cur) or 1
    manifest = load_json(root / "ledger" / "manifest.json", {"chapters": {}})
    mch = manifest.get("chapters", {})
    gates = prog.setdefault("gates", {})
    cur_phase = prog.get("phase", "production")
    changed = False
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # ---- 三态切换 ----
    if args.phase:
        new = args.phase
        if new == cur_phase:
            print(f"当前已是 {new}，无需切换")
        elif new == "inception" and cur_phase == "production":
            print("拒绝退回 inception：已提交正文的项目不得回到自由态。")
            print("  要试另一种可能，用分支：python scripts/branch.py <项目> --new bNNN --name \"...\"")
            return 1
        elif new in ("development", "production"):
            blocking = [g for g in ("G0", "G1", "G2", "G3")
                        if gates.get(g, {}).get("state") != "approved"]
            if new == "production" and blocking:
                print(f"拒绝进入 production：硬门禁 {blocking} 尚未 approved")
                print("  先把 G0–G3 逐级批准（--gate Gn approved 会查材料）")
                return 1
            if new == "development" and cur_phase == "production":
                if not args.reason:
                    print("拒绝退回 development：需 --reason 说明改什么（会写成一条 R3 提案）")
                    return 1
                rid = new_request(root, args.reason, f"{cur_phase} → development")
                print(f"已登记修订提案 {rid}（status=proposed，等裁决）")
                log_change(root, f"- {now} phase {cur_phase}→{new}：{args.reason}（{rid}）")
            else:
                log_change(root, f"- {now} phase {cur_phase}→{new}")
            prog["phase"] = new
            prog["phase_since"] = now
            changed = True
            print(f"工作态 {cur_phase} → {new}")
        else:
            print(f"错误：phase 取 {'/'.join(PHASES)}", file=sys.stderr)
            return 2

    # ---- 门禁 ----
    if args.gate:
        g, st = args.gate
        if st not in STATES:
            print(f"错误：状态必须是 {'/'.join(STATES)}", file=sys.stderr)
            return 2
        if g not in ORDER:
            print("错误：门禁取 G0–G7", file=sys.stderr)
            return 2
        if prog.get("phase", "production") == "inception" and st != "not_started":
            print(f"拒绝在 inception 态改门禁：{g} → {st}")
            print("  探索阶段只聊素材、不批门禁。先 --phase development")
            return 1
        if st == "approved":
            missing = []
            for pg in PREREQ.get(g, []):
                if gates.get(pg, {}).get("state") != "approved":
                    missing.append(f"前置门禁 {pg} 未 approved")
            missing.extend(material_check(g, root))
            if missing:
                print(f"拒绝批准 {g}：")
                for m in missing:
                    print(f"  [ERR ] {m}")
                return 1
        entry = gates.setdefault(g, {"state": "not_started"})
        entry["state"] = st
        entry["kind"] = "hard" if g in HARD else "soft"
        if st in ("approved", "revision_required"):
            entry["decided_at"] = now
        if st == "approved" and g in LOCKED:
            lockp = root / "state" / "setting_lock.json"
            lock = load_json(lockp, {}) or {}
            for rel in LOCKED[g]:
                f = root / rel
                if f.is_file():
                    lock[rel] = {"hash": hashlib.sha256(
                        f.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                                 "approved_at": now, "via": g}
            save_json(lockp, lock)
        changed = True
        print(f"门禁 {g}（{'硬' if g in HARD else '软'}）→ {st}")

    if args.set_stage:
        t = args.set_stage
        if t not in ORDER:
            print("错误：stage 取 G0–G7", file=sys.stderr)
            return 2
        if prog.get("phase", "production") == "inception" and ORDER[t] > ORDER["G3"]:
            print(f"拒绝跳转到 {t}：inception 态只能停在小节素材，不进入生产阶段")
            return 1
        blocking = [g for g in ORDER if ORDER[g] < ORDER[t] and g in HARD
                    and gates.get(g, {}).get("state") != "approved"]
        if blocking:
            print(f"拒绝跳转 {t}：硬门禁 {blocking} 尚未 approved")
            return 1
        prog["stage"] = t
        changed = True
        print(f"阶段 → {t}")

    if args.next:
        if prog.get("phase", "production") != "production":
            print(f"当前是 {prog.get('phase')} 态，不推进章节。切到 production 再续写。")
            return 1
        if cur not in mch:
            print(f"无法进入下一章：{cur} 无提交记录。")
            print("  推进由唯一入口负责：python scripts/commit_chapter.py <项目根> --chapter " + cur)
            return 1
        if mch[cur].get("status") == "draft":
            print(f"无法进入下一章：{cur} 只是草稿提交。")
            return 1
        print(f"{cur} 已提交；进度在正式提交时已自动推进（当前 {cur}）。")
        print("  若 progress 与 manifest 不一致，跑 validate.py --repair")
        return 0

    if changed:
        prog["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_json(root / "state" / "progress.json", prog)

    done = prog.get("completed", [])
    body = sum(1 for p in (root / "chapters").glob("*.md")) if (root / "chapters").is_dir() else 0
    uncommitted = body - len([c for c in done if c in mch])
    print(f"\n项目：{cfg['title']}（{cfg['genre']}）")
    print(f"工作态：{prog.get('phase', 'production')}（自 {prog.get('phase_since', '未记录')}）")
    print(f"阶段：{prog.get('stage', '?')}｜当前：{cur}（{vol_of(n, cpv)}）")
    print(f"已完成：{len(done)} 章｜正文 {body} 个｜未提交 {max(uncommitted, 0)} 个")
    print("门禁：")
    for g in [f"G{i}" for i in range(8)]:
        e = gates.get(g, {})
        print(f"  {g} [{'硬' if g in HARD else '软'}] {e.get('state', 'not_started')}")
    if prog.get("pending_confirm"):
        print("提示：存在未确认项（pending_confirm=true）")
    if (root / "state" / "transactions" / "pending.json").exists():
        print("警告：存在未完成事务，跑 commit_chapter.py --recover")
    return 0


if __name__ == "__main__":
    sys.exit(main())
