#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""五层记忆（2.2）。

L0 当前工作上下文 / L1 近期连续性 / L2 关键事件 / L3 全书结构 / L4 原始档案。

三条硬规则：
  1. 只有**已提交**的章节才能进记忆（草稿不进，避免把后来删掉的情节当成事实）。
  2. 每条事件必须带 trace（章节文件 + 原文引句），摘要不能脱离原文。
  3. 原文情态不得提升：原文写"怀疑"，摘要不许写成"确认"。

用法:
    python memory.py <项目根> --slice [--chapter c003]
    python memory.py <项目根> --sync [--inbox memory/inbox.json]
    python memory.py <项目根> --query "季珩"
    python memory.py <项目根> --audit
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from validate import validate  # noqa: E402

SCHEMA = SCRIPTS.parent / "schemas" / "events.schema.json"
L1_WINDOW = 5
MOOD = ("怀疑", "可能", "据说", "似乎", "未必", "猜测", "不知", "大约")
HARDEN = ("确认", "证明", "已经", "确实", "毫无疑问", "一定")


def cno(name: str):
    m = re.search(r"c(\d+)", str(name))
    return int(m.group(1)) if m else None


def load_json(p: Path, default):
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def save_json(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def manifest_chapters(root: Path):
    return load_json(root / "ledger" / "manifest.json", {"chapters": {}}).get("chapters", {})


def committed_keys(root: Path):
    man = manifest_chapters(root)
    return sorted([k for k, v in man.items() if v.get("status") != "draft"], key=lambda x: cno(x) or 0)


def chap_file(root: Path, key: str):
    for p in (root / "chapters").glob("*.md"):
        if cno(p.stem) == cno(key):
            return p
    return None


def events_path(root: Path):
    return root / "memory" / "events.json"


def rebuild_views(root: Path):
    """重建 L1 近期摘要与 L2 开放事件索引。"""
    ev = load_json(events_path(root), {"events": {}}).get("events", {})
    keys = committed_keys(root)
    recent = keys[-L1_WINDOW:]

    l1 = ["# L1 近期连续性（最近 %d 章）" % L1_WINDOW, "",
          "> 只含已提交章节。摘要必须能在 trace 引句里找到依据。", ""]
    for k in recent:
        items = [e for e in ev.values() if e.get("chapter") == k and e.get("status") != "void"]
        l1.append(f"## {k}")
        if not items:
            l1.append("- （本章无事件记录，需补 sync）")
        for e in sorted(items, key=lambda x: {"high": 0, "mid": 1, "low": 2}.get(x.get("importance"), 2)):
            l1.append(f"- [{e.get('importance')}] {e.get('summary')}（{e.get('type')}；trace：「{e.get('trace', {}).get('quote', '')}」）")
        l1.append("")
    (root / "memory" / "l1_recent.md").write_text("\n".join(l1), encoding="utf-8")

    opens = [e for e in ev.values() if e.get("status") == "active" and e.get("importance") in ("high", "mid")]
    opens.sort(key=lambda x: ({"high": 0, "mid": 1}.get(x.get("importance"), 2), cno(x.get("chapter")) or 0))
    l2 = ["# L2 关键事件（active，high / mid）", ""]
    for e in opens:
        cons = "；".join(e.get("consequences") or []) or "（未写后果）"
        l2.append(f"- {e.get('chapter')}｜{e.get('summary')}｜后果：{cons}｜伏笔：{', '.join(e.get('related_threads') or []) or '—'}")
    if not opens:
        l2.append("- （无）")
    (root / "memory" / "l2_open.md").write_text("\n".join(l2), encoding="utf-8")
    return len(ev)


def do_slice(root: Path, chapter: str):
    prog = load_json(root / "state" / "progress.json", {})
    cur = chapter or prog.get("current_chapter", "c001")
    man = manifest_chapters(root)
    ev = load_json(events_path(root), {"events": {}}).get("events", {})
    cfgs = load_json(root / "state" / "config.json", {})
    cpv = cfgs.get("chapters_per_volume", 33)
    n = cno(cur) or 1
    vol = f"v{(n - 1) // cpv + 1:02d}"

    out = [f"# L0–L4 记忆切片｜{cur}", ""]
    chars = []

    out.append(f"## L0 当前工作上下文（{cur}）")
    cards = root / "outline" / "chapters.md"
    line = ""
    if cards.is_file():
        for l in cards.read_text(encoding="utf-8").splitlines():
            if cur in l or re.search(rf"\|\s*{n}\s*\|", l):
                line = l.strip()
                break
    out.append(f"- 章节卡：{line or '（未找到，先补 outline/chapters.md）'}")
    prev = [k for k in committed_keys(root) if (cno(k) or 0) < n]
    if prev:
        pe = [e for e in ev.values() if e.get("chapter") == prev[-1]]
        out.append(f"- 上一章退出状态（{prev[-1]}）：" +
                   ("；".join(e.get("summary", "") for e in pe) or "（无事件记录）"))
    out.append("")

    out.append(f"## L1 近期连续性（最近 {L1_WINDOW} 章）")
    l1p = root / "memory" / "l1_recent.md"
    if l1p.exists():
        body = [l for l in l1p.read_text(encoding="utf-8").splitlines() if l.startswith("- ") or l.startswith("## c")]
        out.extend(body[:40])
    else:
        out.append("- （未生成，跑 memory.py --sync）")
    out.append("")

    out.append("## L2 关键事件（仍 open）")
    l2p = root / "memory" / "l2_open.md"
    if l2p.exists():
        out.extend([l for l in l2p.read_text(encoding="utf-8").splitlines() if l.startswith("- ")][:20])
    else:
        out.append("- （未生成）")
    out.append("")

    out.append(f"## L3 全书结构（当前 {vol}）")
    sp = root / "outline" / "spine.md"
    if sp.is_file():
        stext = sp.read_text(encoding="utf-8")
        m = re.search(r"^\s*(?:[-|]\s*)?一句话主线\s*[:：]\s*(.+)$", stext, flags=re.M)
        if not m:
            m = re.search(r"^#{1,6}\s*一句话[^\n]*\n+([^\n#|]+)", stext, flags=re.M)
        out.append(f"- 主线：{m.group(1).strip() if m else '（未填）'}")
    vm = root / "outline" / "volumes.md"
    if vm.is_file():
        vtext = vm.read_text(encoding="utf-8")
        vn = int(vol[1:])
        seg = re.search(rf"^#{{1,6}}[^\n]*(?:卷\s*{vn}|{vol})[^\n]*\n[\s\S]*?(?=\n#{{1,6}}[^\n]*(?:卷\s*\d+|v\d+)|\Z)",
                        vtext, flags=re.M)
        goal = ""
        if seg:
            g = (re.search(r"^\|\s*卷目标\s*\|\s*(.+?)\s*\|", seg.group(0), flags=re.M)
                 or re.search(r"^\s*[-|]?\s*卷目标\s*[:：]\s*(.+)$", seg.group(0), flags=re.M))
            goal = g.group(1).strip() if g else ""
        out.append(f"- 本卷目标：{goal or '（未找到本卷条目）'}")
    out.append("")

    out.append("## L4 原始档案（只列索引，不加载正文）")
    files = sorted((root / "chapters").glob("*.md"), key=lambda p: cno(p.stem) or 0)
    out.append(f"- chapters/：{len(files)} 个文件" +
               (f"，{files[0].name} → {files[-1].name}" if files else ""))
    for sub in ("bible", "outline"):
        d = root / sub
        if d.is_dir():
            out.append(f"- {sub}/：{', '.join(sorted(p.name for p in d.glob('*.md')))}")
    out.append("- 需要早期细节时按关键词检索原文：`python scripts/memory.py <项目> --query \"关键词\"`")
    out.append("")

    text = "\n".join(out)
    print(text)
    print(f"== 预算 ==\n本次加载约 {len(re.sub(r'\s', '', text))} 字；"
          f"L4 未加载（原文 {sum(len(p.read_text(encoding='utf-8')) for p in files)} 字）")
    return 0


def do_sync(root: Path, inbox: Path):
    man = manifest_chapters(root)
    data = load_json(inbox, {"events": []})
    items = data.get("events") or []
    if not items:
        print("错误：inbox 里没有事件", file=sys.stderr)
        return 2

    store = load_json(events_path(root), {"events": {}})
    ev = store.setdefault("events", {})
    errors, added = [], []
    for it in items:
        ch = str(it.get("chapter", ""))
        summ = str(it.get("summary", ""))
        quote = str((it.get("trace") or {}).get("quote", ""))
        if ch not in man or man[ch].get("status") == "draft":
            errors.append(f"{ch or '?'}：未提交章节，不能进记忆（先 commit）")
            continue
        cf = chap_file(root, ch)
        if cf is None or quote not in cf.read_text(encoding="utf-8"):
            errors.append(f"{ch}：trace 引句在正文中找不到「{quote[:16]}」")
            continue
        if len(summ) < 3:
            errors.append(f"{ch}：summary 过短")
            continue
        if any(m in quote for m in MOOD) and any(h in summ for h in HARDEN) \
                and not any(m in summ for m in MOOD):
            errors.append(f"{ch}：摘要把原文的推测写成了确定（情态提升）")
            continue
        eid = next((k for k, v in ev.items() if v.get("chapter") == ch and v.get("summary") == summ), None)
        if eid:
            continue
        eid = f"E{len(ev) + 1:03d}"
        ev[eid] = {
            "chapter": ch, "type": it.get("type", "plot"),
            "participants": it.get("participants") or [],
            "summary": summ,
            "consequences": it.get("consequences") or [],
            "related_threads": it.get("related_threads") or [],
            "importance": it.get("importance", "mid"),
            "status": it.get("status", "active"),
            "trace": {"file": (it.get("trace") or {}).get("file") or cf.name,
                      "quote": quote,
                      "locator": (it.get("trace") or {}).get("locator", "")},
        }
        added.append(eid)

    if errors:
        print("拒绝写入：")
        for e in errors:
            print(f"  [ERR ] {e}")
        return 1

    store["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_json(events_path(root), store)
    rebuild_views(root)
    done = root / "memory" / "inbox.done.jsonl"
    with done.open("a", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    save_json(inbox, {"events": []})
    print(f"已写入 {len(added)} 条事件：{', '.join(added) or '（全部已存在，跳过）'}")
    print("已刷新 memory/l1_recent.md 与 memory/l2_open.md")
    return 0


def do_query(root: Path, kw: str):
    ev = load_json(events_path(root), {"events": {}}).get("events", {})
    hits = []
    for eid, e in ev.items():
        blob = " ".join([e.get("summary", "")] + list(e.get("consequences") or [])
                        + list(e.get("participants") or []) + list(e.get("related_threads") or []))
        if kw in blob or kw in e.get("trace", {}).get("quote", ""):
            hits.append((eid, e))
    print(f"== 检索「{kw}」：{len(hits)} 条事件 ==")
    for eid, e in hits:
        print(f"  {eid} {e.get('chapter')}｜{e.get('summary')}｜{e.get('importance')}/{e.get('status')}")
        print(f"      trace：{e.get('trace', {}).get('file')}「{e.get('trace', {}).get('quote', '')[:30]}」")
    if not hits:
        print("  （无命中；换关键词，或该情节尚未 sync）")
    return 0


def do_audit(root: Path):
    errors, warns = [], []
    store = load_json(events_path(root), None)
    if store is None:
        print("错误：memory/events.json 不存在", file=sys.stderr)
        return 2
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    errors.extend(validate(store, schema))

    man = manifest_chapters(root)
    for eid, e in (store.get("events") or {}).items():
        ch = e.get("chapter", "")
        if ch not in man or man[ch].get("status") == "draft":
            errors.append(f"{eid}：指向未提交章节 {ch}")
            continue
        cf = chap_file(root, ch)
        quote = e.get("trace", {}).get("quote", "")
        if cf is None or quote not in cf.read_text(encoding="utf-8"):
            errors.append(f"{eid}：trace 引句在 {ch} 正文中不存在")
            continue
        summ = e.get("summary", "")
        if any(m in quote for m in MOOD) and any(h in summ for h in HARDEN) \
                and not any(m in summ for m in MOOD):
            warns.append(f"{eid}：原文是推测（含「{[m for m in MOOD if m in quote][0]}」），摘要写成确定")
        if e.get("importance") == "high" and not (e.get("consequences") or []):
            warns.append(f"{eid}：high 事件未写后果，长程推演会断")

    print(f"== 记忆审计 ==")
    print(f"  事件 {len(store.get('events') or {})} 条｜ERROR {len(errors)} / WARN {len(warns)}")
    for e in errors:
        print(f"  [ERR ] {e}")
    for w in warns:
        print(f"  [WARN] {w}")
    return 0 if not errors else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="五层记忆")
    ap.add_argument("root")
    ap.add_argument("--slice", action="store_true")
    ap.add_argument("--chapter")
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--inbox")
    ap.add_argument("--query")
    ap.add_argument("--audit", action="store_true")
    args = ap.parse_args()
    root = Path(args.root).expanduser().resolve()

    if args.slice:
        return do_slice(root, args.chapter)
    if args.sync:
        inbox = Path(args.inbox) if args.inbox else root / "memory" / "inbox.json"
        if not inbox.is_file():
            print(f"错误：{inbox} 不存在", file=sys.stderr)
            return 2
        return do_sync(root, inbox)
    if args.query:
        return do_query(root, args.query)
    if args.audit:
        return do_audit(root)
    print("错误：需 --slice / --sync / --query / --audit 之一", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
