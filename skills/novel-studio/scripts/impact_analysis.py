#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设定变更影响分析（2.2）。

2.2 的变化：从"一张字面命中清单"升级为**三层判定**——
  必须修改：结构化依赖成立（人物在已提交章出场且台账有状态 / 命中变更落点）
  建议修改：正文提及但无台账状态或该章未提交
  可以保留：仅审稿或旁证命中，正文不必动

判定只用盘上数据（manifest、ledger.characters、clock），不做语义猜测。

用法:
    python impact_analysis.py <项目根> --field "季珩.缺陷" --new "偏执"
    python impact_analysis.py <项目根> --field "季珩.缺陷" --new "偏执" --level R3
    python impact_analysis.py <项目根> --keyword "鬼谷"
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path


def cno(stem: str):
    m = re.search(r"c(\d+)", stem)
    return int(m.group(1)) if m else None


def load_json(p: Path, default):
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def scan_text(p: Path, terms):
    hits = []
    try:
        lines = p.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return hits
    for i, line in enumerate(lines, 1):
        if any(t and t in line for t in terms):
            hits.append({"line": i, "text": line.strip()[:70]})
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description="设定变更影响分析（三层判定）")
    ap.add_argument("root")
    ap.add_argument("--field", help="如 季珩.缺陷")
    ap.add_argument("--new", help="新值，如 偏执")
    ap.add_argument("--keyword", action="append", default=[])
    ap.add_argument("--level", default="R3", choices=["R0", "R1", "R2", "R3", "R4"],
                    help="修订级别，影响下一步提示")
    args = ap.parse_args()

    if not args.field and not args.keyword:
        print("错误：需 --field 或 --keyword", file=sys.stderr)
        return 2

    root = Path(args.root).expanduser().resolve()
    terms = list(args.keyword)
    person = ""
    if args.field:
        parts = [t for t in args.field.split(".") if t]
        person = parts[0] if parts else ""
        terms.extend(parts)
    if args.new:
        terms.append(args.new)
    terms = sorted({t.strip() for t in terms if t and t.strip()})

    buckets = {"chapters": [], "bible": [], "outline": [], "review": [], "threads": []}

    chdir = root / "chapters"
    if chdir.is_dir():
        for p in sorted(chdir.glob("*.md"), key=lambda x: cno(x.stem) or 10**9):
            h = scan_text(p, terms)
            if h:
                buckets["chapters"].append({"chapter": f"c{cno(p.stem):03d}", "file": p.name, "hits": h})

    for sub in ("bible", "outline"):
        d = root / sub
        if d.is_dir():
            for p in sorted(d.glob("*.md")):
                h = scan_text(p, terms)
                if h:
                    buckets[sub].append({"file": f"{sub}/{p.name}", "hits": h})

    rd = root / "review"
    if rd.is_dir():
        for p in sorted(rd.glob("*.md")):
            h = scan_text(p, terms)
            if h:
                buckets["review"].append({"file": f"review/{p.name}", "hits": h})

    tp = root / "ledger" / "threads.json"
    for tid, t in (load_json(tp, {}) or {}).items():
        if not isinstance(t, dict):
            continue
        blob = f"{t.get('desc', '')} {t.get('payoff_note', '')}"
        if any(x in blob for x in terms):
            buckets["threads"].append({"id": tid, "desc": t.get("desc", ""),
                                       "planted": t.get("planted"), "plan_reveal": t.get("plan_reveal")})

    # ---- 三层判定 ----
    manifest = (load_json(root / "ledger" / "manifest.json", {"chapters": {}}) or {}).get("chapters", {})
    ledger = load_json(root / "ledger" / "ledger.json", {}) or {}
    ch_state = (ledger.get("characters") or {}).get(person, {}) if person else {}
    stateful = any(ch_state.get(k) for k in ("knows", "possessions", "condition", "status", "location"))

    must, should, may = [], [], []
    for c in buckets["chapters"]:
        committed = c["chapter"] in manifest
        if person and stateful and committed:
            must.append({"target": c["chapter"], "file": c["file"], "hits": len(c["hits"]),
                         "依据": f"{person} 在本章出场、本章已提交、台账有状态（knows/possessions/condition/status）"})
        elif committed:
            should.append({"target": c["chapter"], "file": c["file"], "hits": len(c["hits"]),
                           "依据": "本章已提交但无该人物台账状态，改与不改都立得住，改了更一致"})
        else:
            should.append({"target": c["chapter"], "file": c["file"], "hits": len(c["hits"]),
                           "依据": "本章未提交，可随写随改"})

    for f in buckets["bible"] + buckets["outline"]:
        must.append({"target": f["file"], "file": f["file"], "hits": len(f["hits"]),
                     "依据": "变更落点：设定本身要被改写"})

    for f in buckets["review"]:
        may.append({"target": f["file"], "file": f["file"], "hits": len(f["hits"]),
                    "依据": "仅审稿记录命中，正文不动则无需改"})

    chs = [c["chapter"] for c in buckets["chapters"]]

    print(f"检索词：{' / '.join(terms)}")
    print(f"修订级别：{args.level}")
    print(f"\n== 影响面 ==")
    print(f"  章节 {len(chs)} 个：{', '.join(chs[:15])}{' …' if len(chs) > 15 else ''}")
    print(f"  设定/大纲文件 {len(buckets['bible']) + len(buckets['outline'])} 个")
    print(f"  审稿文件 {len(buckets['review'])} 个")
    print(f"  伏笔 {len(buckets['threads'])} 条：{', '.join(t['id'] for t in buckets['threads'])}")

    for label, items in (("必须修改", must), ("建议修改", should), ("可以保留", may)):
        print(f"\n== {label}（{len(items)}）==")
        if not items:
            print("  （无）")
        for x in items[:8]:
            print(f"  {x['target']}｜命中 {x['hits']} 处｜依据：{x['依据']}")

    # 写 revision_map
    rmap = root / "state" / "revision_map.json"
    data = load_json(rmap, {"changes": []})
    if not isinstance(data.get("changes"), list):
        data["changes"] = []
    entry = {
        "id": f"RM-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "level": args.level,
        "field": args.field or "",
        "new": args.new or "",
        "terms": terms,
        "chapters": chs,
        "threads": [t["id"] for t in buckets["threads"]],
        "files": [f["file"] for f in buckets["bible"]] + [f["file"] for f in buckets["outline"]],
        "plan": {
            "must_change": [x["target"] for x in must],
            "should_change": [x["target"] for x in should],
            "may_keep": [x["target"] for x in may],
        },
        "evidence": must + should + may,
        "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "pending_approval",
    }
    data["changes"].append(entry)
    rmap.parent.mkdir(parents=True, exist_ok=True)
    rmap.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n== 下一步 ==")
    if args.level == "R1":
        print("  R1 局部修改：只改正文一处，不必走批准；改后重取 hash、重跑 L1")
    elif args.level == "R2":
        print("  R2 单章修改：改正文 → 重跑 L1/L2/L3 → commit（revision 自动 +1）")
    elif args.level == "R4":
        print("  R4 根本重构：先开 2–3 个分支各跑通，再让用户选一个合并")
        print("    python scripts/branch.py <项目> --new b001 --name \"方案A\"")
    else:
        print(f"  R3 设定修改：把变更单交用户裁决（影响 {len(chs)} 章 / {len(buckets['threads'])} 条伏笔）")
        print("  批准后按序执行：设定 → 人物卡 → 受影响章（revision+1）→ 伏笔 → 台账")
    print("\n已记录：state/revision_map.json（" + entry["id"] + "）")
    print("注意：判定只依据结构化数据；语义相关项需人工或 L2 确认。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
