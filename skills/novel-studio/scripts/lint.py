#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L1 文本校验。分级输出：ERROR 阻断提交，WARN 提示，INFO 参考。

2.0 的变化：
  - 文学风格规则不再一律判错。单个陈词出现一两次是 INFO，同一陈词反复出现才是 WARN。
  - 只有结构性错误（全知越界、语域跳级）判 ERROR。
  - 每条问题带行号，便于定位。

用法:
    python lint.py <项目根> --chapter c001
    python lint.py <项目根> --all
    python lint.py <项目根> --all --json
    python lint.py <项目根> --all --strict     # WARN 升为 ERROR
"""

import argparse
import json
import re
import sys
from pathlib import Path

# 只有这些算结构性错误，阻断提交
OMNISCIENT = [
    (r"他不知道(的是)?[，,]", "全知越界：叙述者预告"),
    (r"她不知道(的是)?[，,]", "全知越界：叙述者预告"),
    (r"没有人知道[，,]", "全知越界：叙述者预告"),
    (r"他不知道的是", "全知越界：叙述者预告"),
    (r"多年以后", "全知越界：时间预告"),
    (r"从这一刻起", "全知越界：意义总结"),
    (r"殊不知", "全知越界：叙述者插入"),
]

# 候选信号：不是判决，出现频次才说明问题
CLICHES = [
    (r"不是[^。！？\n]{0,25}而是", "句式「不是…而是…」"),
    (r"并非[^。！？\n]{0,25}而是", "句式「并非…而是…」"),
    (r"仿佛", "陈词「仿佛」"),
    (r"似乎", "陈词「似乎」"),
    (r"像是", "陈词「像是」"),
    (r"犹如", "陈词「犹如」"),
    (r"不禁", "虚词「不禁」"),
    (r"不由得", "虚词「不由得」"),
    (r"竟然", "虚词「竟然」"),
    (r"居然", "虚词「居然」"),
    (r"眼中闪过(一丝|一抹|一道)", "陈词「眼中闪过一丝」"),
    (r"嘴角(勾起|扬起)", "陈词「嘴角勾起」"),
    (r"五味杂陈", "陈词「五味杂陈」"),
    (r"一股暖流", "陈词「一股暖流」"),
    (r"心中一(紧|沉|动|暖)", "陈词「心中一紧」"),
    (r"难以名状", "陈词「难以名状」"),
    (r"默默地", "虚词「默默地」"),
    (r"无声地", "虚词「无声地」"),
]

MODERN_WORDS = ["情绪", "状态", "目标", "效率", "系统", "能量", "维度", "逻辑", "底线", "信息量", "价值观", "心理", "互动", "反馈"]

SEV = {"ERROR": 0, "WARN": 1, "INFO": 2}


def cno(name: str):
    m = re.search(r"c(\d+)", name)
    return int(m.group(1)) if m else None


def cn_len(text: str) -> int:
    body = re.sub(r"^#.*$", "", text, flags=re.M)
    return len(re.sub(r"\s", "", body))


def scan(path: Path, target_words: int, tol: float, dead_names, strict: bool):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    issues = []
    cliche_counts = {}

    def add(level, kind, label, line, snippet):
        if strict and level == "WARN":
            level = "ERROR"
        issues.append({"level": level, "kind": kind, "label": label,
                       "line": line, "snippet": snippet.strip()[:44]})

    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        for pat, label in OMNISCIENT:
            if re.search(pat, line):
                add("ERROR", "视角", label, i, line)
        for pat, label in CLICHES:
            n = len(re.findall(pat, line))
            if n:
                cliche_counts[label] = cliche_counts.get(label, 0) + n
                add("INFO", "陈词", label, i, line)
        for w in MODERN_WORDS:
            if w in line:
                add("WARN", "现代词", f"现代词「{w}」入古装语境，确认是否必要", i, line)

    # 机械重复：同一陈词累计 >=3 次才升级为 WARN
    for label, n in cliche_counts.items():
        if n >= 3:
            issues.append({"level": "ERROR" if strict else "WARN", "kind": "机械重复",
                           "label": f"{label} 出现 {n} 次", "line": 0, "snippet": ""})

    # 段落长度
    para_start = None
    para_lines = 0
    for i, line in enumerate(lines + [""], 1):
        if line.strip() and not line.startswith("#"):
            if para_start is None:
                para_start = i
            para_lines += 1
        else:
            if para_lines > 5:
                add("WARN", "段落", f"单段 {para_lines} 行，建议拆到 5 行内", para_start or 0, "")
            para_lines = 0
            para_start = None

    # 字数
    n_chars = cn_len(text)
    if target_words > 0:
        dev = (n_chars - target_words) / target_words
        if abs(dev) > tol:
            add("WARN", "字数", f"本章 {n_chars} 字，偏离目标 {target_words} 字 {dev:+.0%}（阈值 ±{tol:.0%}）", 0, "")

    # 已死亡人物
    for name in dead_names:
        if name in text:
            first = next((i for i, l in enumerate(lines, 1) if name in l), 0)
            add("WARN", "人物", f"已死亡人物「{name}」出现，确认是否为回忆/传闻", first, "")

    # 比喻密度不做字频估算（"像/似"多为普通用字，统计会误报），由 L2/L3 人工判断
    return {
        "chapter": path.stem,
        "chars": n_chars,
        "issues": issues,
        "summary": {lv: sum(1 for x in issues if x["level"] == lv) for lv in SEV},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="L1 文本校验")
    ap.add_argument("root")
    ap.add_argument("--chapter")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--target-words", type=int, default=None, help="默认读 config.chapter_words")
    ap.add_argument("--tol", type=float, default=None, help="默认读 config.word_tolerance")
    ap.add_argument("--strict", action="store_true", help="WARN 升为 ERROR")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    chdir = root / "chapters"
    if not chdir.is_dir():
        print(f"错误：{chdir} 不存在", file=sys.stderr)
        return 2

    cfg = {}
    cpath = root / "state" / "config.json"
    if cpath.exists():
        try:
            cfg = json.loads(cpath.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            cfg = {}
    tw = args.target_words if args.target_words is not None else int(cfg.get("chapter_words", 0))
    tol = args.tol if args.tol is not None else float(cfg.get("word_tolerance", 0.10))

    ledger = {}
    lp = root / "ledger" / "ledger.json"
    if lp.exists():
        try:
            ledger = json.loads(lp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"错误：ledger.json 非法：{e}", file=sys.stderr)
            return 2
    chars = ledger.get("characters", {})
    dead = [n for n, v in chars.items() if isinstance(v, dict) and v.get("status") == "dead"]

    if args.chapter:
        files = sorted(chdir.glob(f"*{args.chapter}.md")) or sorted(chdir.glob(f"{args.chapter}*.md"))
        if len(files) > 1:
            print(f"错误：{args.chapter} 命中多章 {[p.name for p in files]}，请带卷号", file=sys.stderr)
            return 2
        if not files:
            print(f"错误：找不到 {args.chapter}", file=sys.stderr)
            return 2
    elif args.all:
        files = sorted(chdir.glob("*.md"), key=lambda p: cno(p.stem) or 10**9)
    else:
        print("错误：需 --chapter 或 --all", file=sys.stderr)
        return 2

    results = [scan(p, tw, tol, dead, args.strict) for p in files]

    threads_report = []
    tp = root / "ledger" / "threads.json"
    pp = root / "state" / "progress.json"
    if tp.exists() and pp.exists():
        try:
            threads = json.loads(tp.read_text(encoding="utf-8"))
            prog = json.loads(pp.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            threads, prog = {}, {}
        cur = cno(prog.get("current_chapter", "")) or 10**9
        for tid, t in threads.items():
            if isinstance(t, dict) and t.get("status") == "open":
                pn = cno(t.get("plan_reveal", "")) or 10**9
                if pn <= cur:
                    threads_report.append({"id": tid, "label": f"伏笔 {tid} 计划 {t['plan_reveal']} 回收，已超期"})

    tot = {lv: sum(r["summary"][lv] for r in results) for lv in SEV}

    if args.json:
        print(json.dumps({"chapters": results, "threads": threads_report,
                          "total": tot}, ensure_ascii=False, indent=2))
    else:
        for r in results:
            print(f"\n== {r['chapter']}  {r['chars']} 字  E{r['summary']['ERROR']} / W{r['summary']['WARN']} / I{r['summary']['INFO']} ==")
            for x in r["issues"]:
                tag = {"ERROR": "[ERR ]", "WARN": "[WARN]", "INFO": "[INFO]"}[x["level"]]
                loc = f"L{x['line']} " if x["line"] else ""
                tail = f"｜{x['snippet']}" if x["snippet"] else ""
                print(f"  {tag} {loc}{x['kind']}｜{x['label']}{tail}")
        if threads_report:
            print("\n== 伏笔 ==")
            for t in threads_report:
                print(f"  [WARN] {t['label']}")
        print(f"\n合计：ERROR {tot['ERROR']} / WARN {tot['WARN']} / INFO {tot['INFO']}")
        print("结论：" + ("存在结构性错误，不得提交。" if tot["ERROR"] else "无结构性错误，可进入 L2 逻辑校验。"))

    return 1 if tot["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
