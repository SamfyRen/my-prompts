#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合稿导出，带完整性检查。

2.0 变化：合稿前先查缺号、重复、未提交。有缺章不会静默成功，
要么中止，要么显示缺失清单后带 --allow-gaps 继续。

用法:
    python assemble.py <项目根> --out 合稿.md
    python assemble.py <项目根> --out 合稿.md --from c010 --to c050
    python assemble.py <项目根> --out 合稿.md --allow-gaps
"""

import argparse
import json
import re
import sys
from pathlib import Path


def cno(stem: str):
    m = re.search(r"c(\d+)", stem)
    return int(m.group(1)) if m else None


def cn_len(text: str) -> int:
    body = re.sub(r"^#.*$", "", text, flags=re.M)
    return len(re.sub(r"\s", "", body))


def main() -> int:
    ap = argparse.ArgumentParser(description="合稿导出")
    ap.add_argument("root")
    ap.add_argument("--out", required=True)
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--no-separator", action="store_true")
    ap.add_argument("--allow-gaps", action="store_true", help="允许缺章继续")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    chdir = root / "chapters"
    if not chdir.is_dir():
        print(f"错误：{chdir} 不存在", file=sys.stderr)
        return 2

    files = [p for p in chdir.glob("*.md") if cno(p.stem) is not None]
    files.sort(key=lambda p: cno(p.stem))
    lo = cno(args.start) if args.start else None
    hi = cno(args.end) if args.end else None
    files = [p for p in files if (lo is None or cno(p.stem) >= lo) and (hi is None or cno(p.stem) <= hi)]
    if not files:
        print("错误：区间内无章节", file=sys.stderr)
        return 2

    # 完整性检查
    nos = [cno(p.stem) for p in files]
    dup = {n for n in nos if nos.count(n) > 1}
    gaps = []
    if lo is None or hi is None:
        for a, b in zip(nos, nos[1:]):
            gaps.extend(range(a + 1, b))
    else:
        gaps = [n for n in range(lo, hi + 1) if n not in nos]

    manifest = {}
    mp = root / "ledger" / "manifest.json"
    if mp.exists():
        try:
            manifest = json.loads(mp.read_text(encoding="utf-8")).get("chapters", {})
        except json.JSONDecodeError:
            manifest = {}
    uncommitted = [p.name for p in files if f"c{cno(p.stem):03d}" not in manifest]

    blocking, warnings = [], []
    if dup:
        blocking.append(f"章号重复：{sorted(f'c{n:03d}' for n in dup)}")
    if gaps:
        blocking.append(f"缺章 {len(gaps)} 个：{', '.join(f'c{n:03d}' for n in gaps[:12])}{' …' if len(gaps) > 12 else ''}")
    if uncommitted:
        warnings.append(f"未提交 {len(uncommitted)} 章：{', '.join(uncommitted[:8])}{' …' if len(uncommitted) > 8 else ''}（可导出草稿，正式交付前应全部提交）")

    if blocking or warnings:
        print("== 完整性检查 ==")
        for p in blocking:
            print(f"  [ERR ] {p}")
        for p in warnings:
            print(f"  [WARN] {p}")

    if blocking and not args.allow_gaps:
        print("\n已中止：缺章或重复章会破坏交付完整性。修复后重跑，或加 --allow-gaps 强行合稿。")
        return 1
    if blocking:
        print("\n按 --allow-gaps 继续合稿（含缺章）。\n")
    elif warnings:
        print("\n未提交章节按草稿处理，继续合稿。\n")

    # 合稿
    title = ""
    lpath = root / "ledger" / "ledger.json"
    if lpath.exists():
        try:
            title = json.loads(lpath.read_text(encoding="utf-8")).get("meta", {}).get("title", "")
        except json.JSONDecodeError:
            pass

    parts = []
    if blocking:
        parts.append("# 【草稿·含缺章】仅供内部检查，不得作为正式交付\n")
    elif warnings:
        parts.append("# 【草稿·含未提交章节】仅供内部预览，不得作为正式交付\n")
    if title:
        parts.append(f"# {title}\n")
    total = 0
    for p in files:
        text = p.read_text(encoding="utf-8").strip()
        total += cn_len(text)
        if not args.no_separator and parts:
            parts.append("\n---\n")
        parts.append(text + "\n")

    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")

    print(f"合稿完成：{out}")
    print(f"  章数 {len(files)}｜字数 {total}｜首末 {files[0].name} → {files[-1].name}")
    if gaps:
        print(f"  注意：含 {len(gaps)} 个缺章，仅供内部检查，不宜交付。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
