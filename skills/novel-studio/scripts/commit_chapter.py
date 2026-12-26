#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""章节提交（2.1 两阶段事务 + 真门禁）。

正式提交必须同时满足：
  1 配置与四份 JSON 通过 Schema
  2 硬门禁 G0–G3 已 approved
  3 章号等于 progress.current_chapter
  4 L1 结构性错误 = 0
  5 审稿报告存在，正文 hash 与当前正文一致
  6 L2 八问全部有结论，无未处置的"否"
  7 L3 六维齐全、均有证据，加权总分 >= config.pass_score
  8 ledger.clock 已记录本章（台账确实回写过）

两阶段：
  prepare  校验全过 → 写 state/transactions/pending.json（含目标状态与回滚快照）
  apply    写 manifest → 写 progress → 回读核对 → 标 committed → history.jsonl → 删 pending

用法:
    python commit_chapter.py <项目根> --chapter c001
    python commit_chapter.py <项目根> --chapter c001 --draft     # 草稿，不计完成
    python commit_chapter.py <项目根> --hash c001                # 打印正文 hash（写审稿用）
    python commit_chapter.py <项目根> --recover                  # 处理未完成事务
"""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lint import scan  # noqa: E402
from validate import load_json, validate  # noqa: E402

WEIGHTS = {
    "变化与目标": 20,
    "转折与代价": 20,
    "信息节奏": 15,
    "人物与台词": 20,
    "语言与语域": 15,
    "钩子与悬置": 10,
}
DIM_ALIAS = {
    "变化与目标": "变化与目标", "目标与变化": "变化与目标",
    "转折与代价": "转折与代价", "代价与转折": "转折与代价",
    "信息节奏": "信息节奏", "人物与台词": "人物与台词", "人物": "人物与台词",
    "语言与语域": "语言与语域", "语域": "语言与语域",
    "钩子与悬置": "钩子与悬置", "悬置": "钩子与悬置",
}
HARD = ("G0", "G1", "G2", "G3")
SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def vol_of(n: int, cpv: int) -> str:
    return f"v{(n - 1) // cpv + 1:02d}"


def atomic_write(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)


def schema_check(obj, name, errors):
    sp = SCHEMA_DIR / name
    if not sp.exists():
        errors.append(f"缺少 Schema {name}")
        return
    for e in validate(obj, json.loads(sp.read_text(encoding="utf-8"))):
        errors.append(f"[{name}] {e}")


def parse_deepcheck(text: str):
    """解析 `## L2 深查` 四小节。返回 (present, errors)。

    每行四栏：检查项 | 结论 | 证据 | 处置。
    FAIL 不得提交；WARN 未写处置视为 FAIL；结论只认 PASS/WARN/FAIL/N/A。
    """
    if not re.search(r"^##\s*L2\s*深查", text, flags=re.M):
        return False, []
    errs = []
    for name in ("连续性", "人物", "因果", "信息"):
        m = re.search(rf"^###\s*{name}[^\n]*\n([\s\S]+?)(?=\n###|\n##\s|\Z)", text, flags=re.M)
        if not m:
            errs.append(f"L2 深查缺「{name}」小节")
            continue
        rows = [l.strip() for l in m.group(1).splitlines() if l.strip().startswith("|")]
        rows = [r for r in rows if not re.match(r"^\|[\s\-:|]+\|?$", r)]
        if len(rows) <= 1:
            errs.append(f"L2 深查「{name}」只有表头，没有检查行")
            continue
        for row in rows[1:]:
            cells = [c.strip() for c in row.strip("|").split("|")]
            if len(cells) < 4:
                errs.append(f"L2 深查「{name}」行不足四栏（需 检查项|结论|证据|处置）：{row[:26]}")
                continue
            check, concl, fix = cells[0], cells[1].upper(), cells[3]
            if concl not in ("PASS", "WARN", "FAIL", "N/A"):
                errs.append(f"L2 深查「{name}·{check}」结论须为 PASS/WARN/FAIL/N/A，实为『{cells[1]}』")
            if concl == "FAIL":
                errs.append(f"L2 深查「{name}·{check}」为 FAIL，未处置不得提交")
            if concl == "WARN" and fix in ("", "-", "—", "无"):
                errs.append(f"L2 深查「{name}·{check}」为 WARN 但处置留空（等同 FAIL）")
    return True, errs


def parse_review(text: str):
    """解析审稿报告。返回 (data, errors)。"""
    errors = []
    m = re.search(r"正文\s*hash\s*[:：]\s*([0-9a-f]{64})", text, re.I)
    declared = m.group(1) if m else None
    if not declared:
        errors.append("审稿缺少『正文 hash: <64位>』声明，无法确认审稿对应哪一版正文")

    l2_part = re.split(r"^##\s*L3", text, flags=re.M)[0]
    rows = re.findall(r"^\|\s*([1-8])\s*\|(.+)$", l2_part, flags=re.M)
    answers = {}
    for num, rest in rows:
        cells = [c.strip() for c in rest.split("|")]
        concl = cells[1] if len(cells) > 1 else ""
        ev = cells[2] if len(cells) > 2 else ""
        answers[int(num)] = {"conclusion": concl, "evidence": ev}
    for i in range(1, 9):
        if i not in answers:
            errors.append(f"L2 第 {i} 问缺失结论")
            continue
        a = answers[i]
        if a["conclusion"] not in ("是", "否", "不适用"):
            errors.append(f"L2 第 {i} 问结论必须为 是/否/不适用，实为『{a['conclusion']}』")
        if a["conclusion"] == "否" and "处置" not in a["evidence"]:
            errors.append(f"L2 第 {i} 问为『否』但未给处置（证据列需写「处置：…」）")

    sec3 = text.split("## L3", 1)[1] if "## L3" in text else ""
    scores = {}
    for dim, rest in re.findall(r"^\|\s*([^|]+?)\s*\|(.+)$", sec3, flags=re.M):
        key = DIM_ALIAS.get(dim.strip())
        if not key:
            continue
        cells = [c.strip() for c in rest.split("|")]
        if not cells:
            continue
        try:
            scores[key] = float(re.sub(r"[^\d.]", "", cells[0]))
        except ValueError:
            errors.append(f"L3「{key}」分数不可解析")
            continue
        ev = cells[1] if len(cells) > 1 else ""
        if len(ev) < 6 or ev in ("-", "—", "无"):
            errors.append(f"L3「{key}」缺少正文证据")

    for d in WEIGHTS:
        if d not in scores:
            errors.append(f"L3 缺少维度「{d}」")
    total = sum(scores.get(d, 0) * w for d, w in WEIGHTS.items()) / 100 if scores else 0.0
    return {"hash": declared, "l2": answers, "scores": scores, "total": round(total, 2)}, errors


def do_recover(root: Path):
    p = root / "state" / "transactions" / "pending.json"
    if not p.exists():
        print("无待处理事务")
        return 0
    pend = json.loads(p.read_text(encoding="utf-8"))
    key = pend["chapter"]
    mp = root / "ledger" / "manifest.json"
    pp = root / "state" / "progress.json"
    man = load_json(mp, {"chapters": {}})
    prog = load_json(pp, {})
    man_done = key in man.get("chapters", {}) and man["chapters"][key].get("hash") == pend["hash"]
    prog_done = key in prog.get("completed", []) and prog.get("current_chapter") != key

    if man_done and prog_done:
        print(f"事务已完成，清理：{key}")
    elif not man_done and not prog_done:
        print(f"事务未写入，回滚 pending：{key}")
    elif man_done and not prog_done:
        print(f"manifest 已写、progress 未推进 → 补写 progress：{key}")
        atomic_write(pp, pend["progress_after"])
    else:
        print(f"progress 已推进、manifest 缺失 → 回滚 progress：{key}")
        atomic_write(pp, pend["progress_before"])

    with (root / "state" / "transactions" / "history.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "action": "recover", "chapter": key}, ensure_ascii=False) + "\n")
    p.unlink()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="章节提交（2.1）")
    ap.add_argument("root")
    ap.add_argument("--chapter")
    ap.add_argument("--hash", dest="hash_only")
    ap.add_argument("--draft", action="store_true", help="草稿提交：写记录但不计完成、不推进")
    ap.add_argument("--recover", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()

    if args.recover:
        return do_recover(root)

    if args.hash_only:
        files = sorted((root / "chapters").glob(f"*{args.hash_only}.md"))
        if len(files) != 1:
            print(f"错误：{args.hash_only} 命中 {len(files)} 个文件", file=sys.stderr)
            return 2
        print(sha(files[0].read_text(encoding="utf-8")))
        return 0

    if not args.chapter:
        print("错误：需 --chapter / --hash / --recover", file=sys.stderr)
        return 2

    # 未完成事务先处理
    if (root / "state" / "transactions" / "pending.json").exists():
        print("发现未完成事务，先执行 --recover")
        return 1

    cfg = load_json(root / "state" / "config.json", None)
    if cfg is None:
        print("错误：缺少 state/config.json（2.1 的单一参数来源）", file=sys.stderr)
        return 2

    errors = []
    schema_check(cfg, "config.schema.json", errors)

    files = sorted((root / "chapters").glob(f"*{args.chapter}.md"))
    if len(files) != 1:
        print(f"错误：{args.chapter} 命中 {len(files)} 个文件", file=sys.stderr)
        return 2
    cp = files[0]
    key = f"c{int(re.search(r'c(\d+)', cp.stem).group(1)):03d}"
    text = cp.read_text(encoding="utf-8")
    n_chars = len(re.sub(r"\s", "", re.sub(r"^#.*$", "", text, flags=re.M)))
    h = sha(text)

    prog = load_json(root / "state" / "progress.json", None)
    ledger = load_json(root / "ledger" / "ledger.json", None)
    threads = load_json(root / "ledger" / "threads.json", None)
    if prog is None or ledger is None or threads is None:
        print("错误：progress / ledger / threads 缺失", file=sys.stderr)
        return 2
    schema_check(prog, "progress.schema.json", errors)
    schema_check(ledger, "ledger.schema.json", errors)
    schema_check(threads, "threads.schema.json", errors)

    # 三态门：只有 production 允许提交正文（draft 也不例外）
    phase = prog.get("phase", "production")
    if phase != "production":
        print(f"拒绝提交：当前处于 {phase} 态，只有 production 可提交正文。")
        print("  探索阶段写 ideas/；定型阶段走 G0–G3，再切 production：")
        print("  python scripts/progress.py <项目> --phase production")
        return 1

    # 门禁
    if not args.draft:
        for g in HARD:
            st = prog.get("gates", {}).get(g, {}).get("state")
            if st != "approved":
                errors.append(f"硬门禁 {g} 未 approved（当前 {st}），不得正式提交")
        man0 = load_json(root / "ledger" / "manifest.json", {"chapters": {}})
        prev0 = (man0.get("chapters") or {}).get(key)
        if prog.get("current_chapter") != key and not prev0:
            errors.append(f"章号不符：当前 {prog.get('current_chapter')}，提交 {key}；且 {key} 从未提交，不得越章")

    # L1
    dead = [n for n, v in ledger.get("characters", {}).items()
            if isinstance(v, dict) and v.get("status") == "dead"]
    res = scan(cp, cfg["chapter_words"], cfg["word_tolerance"], dead, strict=False)
    if res["summary"]["ERROR"]:
        errors.append(f"L1 结构性错误 {res['summary']['ERROR']} 个")

    # 台账已回写（clock 记到本章）
    if not any(row.get("chapter") == key for row in ledger.get("clock", [])):
        errors.append(f"ledger.clock 未记录 {key}，台账未回写")

    # 审稿
    rd = root / "review"
    rfiles = sorted(rd.glob(f"*{key}_review.md")) if rd.is_dir() else []
    if len(rfiles) != 1:
        errors.append(f"审稿报告缺失或重复（{len(rfiles)} 个）")
        parsed = {"hash": None, "l2": {}, "scores": {}, "total": 0.0}
    else:
        parsed, rerr = parse_review(rfiles[0].read_text(encoding="utf-8"))
        errors.extend(rerr)
        if parsed["hash"] and parsed["hash"] != h:
            errors.append("审稿报告的正文 hash 与当前正文不一致（正文改过但审稿未重做）")
        review_text = rfiles[0].read_text(encoding="utf-8")
        deep_present, deep_errs = parse_deepcheck(review_text)
        if deep_errs:
            from_key = str(cfg.get("deepcheck_from") or "")
            legacy = False
            if from_key:
                fk = re.search(r"c(\d+)", from_key)
                kn = int(re.search(r"c(\d+)", key).group(1))
                legacy = bool(fk) and kn < int(fk.group(1))
            if legacy:
                print(f"提示：{key} 早于 deepcheck_from={from_key}，L2 深查豁免（仅 {len(deep_errs)} 项未达标）")
            else:
                errors.extend(deep_errs)
        if parsed["total"] < float(cfg.get("pass_score", 75)) and not args.draft:
            errors.append(f"L3 总分 {parsed['total']} < {cfg.get('pass_score', 75)}")

    if errors:
        print("== 拒绝提交 ==")
        for e in errors:
            print(f"  [ERR ] {e}")
        return 1

    cpv = cfg["chapters_per_volume"]
    n = int(re.search(r"c(\d+)", cp.stem).group(1))
    nxt = f"c{n + 1:03d}"

    manifest = load_json(root / "ledger" / "manifest.json", {"chapters": {}})
    if not isinstance(manifest.get("chapters"), dict):
        manifest["chapters"] = {}
    prev = manifest["chapters"].get(key)
    rec = {
        "file": cp.name,
        "words": n_chars,
        "lint_errors": 0,
        "lint_warns": res["summary"]["WARN"],
        "review_score": parsed["total"],
        "commit_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "hash": h,
        "revision": (prev.get("revision", 0) + 1) if prev else 0,
        "volume": vol_of(n, cpv),
        "status": "draft" if args.draft else "final",
        "review": {"scores": parsed["scores"], "total": parsed["total"],
                   "l2_answered": len([a for a in parsed["l2"].values()
                                       if a["conclusion"] in ("是", "否", "不适用")])},
    }
    manifest_after = json.loads(json.dumps(manifest))
    manifest_after["chapters"][key] = rec

    progress_before = json.loads(json.dumps(prog))
    progress_after = json.loads(json.dumps(prog))
    if not args.draft and not prev:
        completed = progress_after.get("completed", [])
        if key not in completed:
            completed.append(key)
        completed.sort(key=lambda x: int(re.search(r"\d+", x).group()))
        progress_after["completed"] = completed
        progress_after["current_chapter"] = nxt
        if progress_after.get("stage") in ("G0", "G1", "G2"):
            progress_after["stage"] = "G4"
    elif not args.draft:
        # 修订已提交章（含 draft 转 final）：只补 completed，不推进 current_chapter
        completed = progress_after.get("completed", [])
        if key not in completed:
            completed.append(key)
            completed.sort(key=lambda x: int(re.search(r"\d+", x).group()))
            progress_after["completed"] = completed
    progress_after["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # prepare
    txdir = root / "state" / "transactions"
    txdir.mkdir(parents=True, exist_ok=True)
    pending = {"chapter": key, "hash": h, "draft": args.draft,
               "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
               "manifest_after": manifest_after,
               "progress_after": progress_after,
               "progress_before": progress_before}
    atomic_write(txdir / "pending.json", pending)

    # apply
    try:
        atomic_write(root / "ledger" / "manifest.json", manifest_after)
        atomic_write(root / "state" / "progress.json", progress_after)
        if json.loads((root / "ledger" / "manifest.json").read_text(encoding="utf-8"))["chapters"][key]["hash"] != h:
            raise RuntimeError("manifest 回读 hash 不符")
        if not args.draft and json.loads((root / "state" / "progress.json").read_text(encoding="utf-8"))["current_chapter"] != nxt:
            raise RuntimeError("progress 回读未推进")
    except Exception as e:  # noqa: BLE001
        print(f"提交中断：{e}\n已保留 pending 事务，执行 --recover 恢复。")
        return 3

    with (txdir / "history.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": pending["at"], "action": "commit", "chapter": key,
                            "hash": h, "total": parsed["total"], "draft": args.draft},
                           ensure_ascii=False) + "\n")
    (txdir / "pending.json").unlink()

    print(f"提交成功 {key} → {rec['volume']}（{'草稿' if args.draft else '正式'}）")
    print(f"  字数 {n_chars}｜L1 E0/W{rec['lint_warns']}｜L3 总分 {parsed['total']}｜修订 {rec['revision']}")
    print(f"  hash {h}")
    if args.draft:
        print("  草稿：未计入完成，未推进进度。")
    else:
        print(f"  下一章 {nxt}（{vol_of(n + 1, cpv)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
