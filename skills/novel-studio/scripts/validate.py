#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""结构与状态一致性校验（L1），2.1。

覆盖：
  1 config / progress / ledger / threads / manifest 五份数据是否符合 Schema
  2 题材专属数据（ledger.genre_data）是否符合 schemas/genre/<genre>.schema.json
  3 manifest 完整性：文件存在、hash 匹配、键与文件名一致、file 不重复、volume 匹配、status 不得冒充完成
  4 进度、提交记录、正文文件三者一致（防状态漂移）
  5 时间线单调、伏笔区间、引用完整性
  6 未完成事务

用法:
    python validate.py <项目根>
    python validate.py <项目根> --json
    python validate.py <项目根> --repair     # 以 manifest 为准重建 progress（写前打印差异）
    python validate.py <项目根> --lenient     # 缺 Schema 时降为 WARN
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SCHEMAS = {
    "config": ("progress_state", "state/config.json", "config.schema.json"),
    "progress": ("progress_state", "state/progress.json", "progress.schema.json"),
    "ledger": ("progress_state", "ledger/ledger.json", "ledger.schema.json"),
    "threads": ("progress_state", "ledger/threads.json", "threads.schema.json"),
    "manifest": ("progress_state", "ledger/manifest.json", "manifest.schema.json"),
}
SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"


def check_type(value, t):
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if t == "boolean":
        return isinstance(value, bool)
    if t == "string":
        return isinstance(value, str)
    if t == "array":
        return isinstance(value, list)
    if t == "object":
        return isinstance(value, dict)
    if t == "null":
        return value is None
    return True


def validate(inst, schema, path="$", errors=None):
    """JSON Schema 子集校验器。支持：
    type(string/number/integer/boolean/object/array/null，可用数组表示多类型)、
    required、properties、additionalProperties(bool 或 schema)、items、
    enum、pattern、minLength、maxLength、minimum、maximum。
    不支持 $ref / allOf / anyOf / oneOf / format / dependencies。
    """
    if errors is None:
        errors = []
    t = schema.get("type")
    if t:
        types = t if isinstance(t, list) else [t]
        if not any(check_type(inst, x) for x in types):
            errors.append(f"{path}: 类型应为 {'/'.join(types)}，实为 {type(inst).__name__}")
            return errors

    if isinstance(inst, dict):
        for r in schema.get("required", []):
            if r not in inst:
                errors.append(f"{path}: 缺少必填字段 '{r}'")
        props = schema.get("properties", {})
        ap = schema.get("additionalProperties", True)
        for k, v in inst.items():
            if k in props:
                validate(v, props[k], f"{path}.{k}", errors)
            elif ap is False:
                errors.append(f"{path}: 不允许的字段 '{k}'")
            elif isinstance(ap, dict):
                validate(v, ap, f"{path}.{k}", errors)

    if isinstance(inst, list):
        it = schema.get("items")
        if isinstance(it, dict):
            for i, v in enumerate(inst):
                validate(v, it, f"{path}[{i}]", errors)

    if "enum" in schema and inst not in schema["enum"]:
        errors.append(f"{path}: 值 {inst!r} 不在枚举 {schema['enum']}")
    if "pattern" in schema and isinstance(inst, str):
        if not re.search(schema["pattern"], inst):
            errors.append(f"{path}: 值 '{inst}' 不匹配 {schema['pattern']}")
    if "minLength" in schema and isinstance(inst, (str, list)):
        if len(inst) < schema["minLength"]:
            errors.append(f"{path}: 长度 {len(inst)} 小于最小 {schema['minLength']}")
    if "maxLength" in schema and isinstance(inst, (str, list)):
        if len(inst) > schema["maxLength"]:
            errors.append(f"{path}: 长度 {len(inst)} 大于最大 {schema['maxLength']}")
    if "minimum" in schema and isinstance(inst, (int, float)) and not isinstance(inst, bool):
        if inst < schema["minimum"]:
            errors.append(f"{path}: {inst} 小于最小 {schema['minimum']}")
    if "maximum" in schema and isinstance(inst, (int, float)) and not isinstance(inst, bool):
        if inst > schema["maximum"]:
            errors.append(f"{path}: {inst} 大于最大 {schema['maximum']}")
    return errors


def load_json(p: Path, default=None):
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def cno(name: str):
    m = re.search(r"c(\d+)", str(name))
    return int(m.group(1)) if m else None


def vol_of(n: int, cpv: int) -> str:
    return f"v{(n - 1) // cpv + 1:02d}"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def repaired_progress(prog, mch, cfg):
    out = json.loads(json.dumps(prog))
    done = sorted([c for c in mch if mch[c].get("status", "final") == "final"],
                  key=lambda x: cno(x) or 0)
    out["completed"] = done
    nxt = (cno(done[-1]) + 1) if done else 1
    out["current_chapter"] = f"c{nxt:03d}"
    out["project"] = out.get("project") or cfg["title"]
    return out


def sha_norm(p: Path) -> str:
    """按归一化换行计算 hash：只对内容变化敏感，不因 CRLF/LF 差异误报。"""
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="结构与状态一致性校验（2.1）")
    ap.add_argument("root")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--repair", action="store_true", help="以 manifest 为准重建 progress")
    ap.add_argument("--lenient", action="store_true", help="缺 Schema 时只 WARN")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    errors, warns = [], []

    data = {}
    for key, (_, rel, fname) in SCHEMAS.items():
        p = root / rel
        if not p.exists():
            errors.append(f"[结构] 文件不存在：{rel}")
            continue
        try:
            data[key] = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"[结构] {rel} JSON 非法：{e}")
            continue
        sp = SCHEMA_DIR / fname
        if not sp.exists():
            (warns if args.lenient else errors).append(f"[Schema] 缺少 {fname}")
            continue
        schema = json.loads(sp.read_text(encoding="utf-8"))
        for e in validate(data[key], schema):
            errors.append(f"[{key}] {e}")

    if errors:
        return report(errors, warns, args.json)

    cfg, prog, ledger = data["config"], data["progress"], data["ledger"]
    threads, manifest = data["threads"], data["manifest"]
    cpv = cfg["chapters_per_volume"]

    # 题材 Schema
    gs = SCHEMA_DIR / "genre" / f"{cfg['genre']}.schema.json"
    gdata = ledger.get("genre_data", {})
    if not gs.exists():
        warns.append(f"[题材] 缺少 schemas/genre/{cfg['genre']}.schema.json")
    elif not gdata:
        warns.append(f"[题材] ledger.genre_data 为空（{cfg['genre']} 的专属数据尚未建立）")
    else:
        for e in validate(gdata, json.loads(gs.read_text(encoding="utf-8"))):
            errors.append(f"[题材:{cfg['genre']}] {e}")

    # 设定锁：G1/G2/G3 批准时记录的 hash，改动必须能在 revision_requests 找到出处
    lockp = root / "state" / "setting_lock.json"
    if lockp.exists():
        try:
            lock = json.loads(lockp.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            lock = {}
            errors.append("[结构] setting_lock.json JSON 非法")
        rr = {}
        rrp = root / "state" / "revision_requests.json"
        if rrp.exists():
            try:
                rr = json.loads(rrp.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                rr = {}
        for rel, rec in (lock or {}).items():
            f = root / rel
            if not f.is_file():
                errors.append(f"[设定] {rel} 已被删除（{rec.get('via')} 批准时存在）")
                continue
            if sha_norm(f) == rec.get("hash"):
                continue
            allowed = [rid for rid, r in rr.items() if isinstance(r, dict)
                       and r.get("status") in ("approved", "merged")
                       and rel in (r.get("affects", {}).get("files") or [])]
            if allowed:
                warns.append(f"[设定] {rel} 已改动，登记于 {', '.join(allowed)}（合并后重跑本校验）")
            else:
                errors.append(f"[设定] {rel} 未经批准被改动（revision_requests 无相应记录）")

    # 正文文件
    chdir = root / "chapters"
    files = sorted(chdir.glob("*.md")) if chdir.is_dir() else []
    file_nos, dup_files = {}, []
    for p in files:
        n = cno(p.stem)
        if n is None:
            warns.append(f"[文件] {p.name} 不符合 vNN_cNNN 命名，已忽略")
            continue
        if n in file_nos:
            dup_files.append(p.name)
        file_nos[n] = p

    # manifest 完整性
    mch = manifest.get("chapters", {})
    seen_files = {}
    for key, rec in mch.items():
        fp = chdir / rec.get("file", "")
        if not rec.get("file"):
            errors.append(f"[manifest] {key} 缺 file")
            continue
        if not fp.is_file():
            errors.append(f"[manifest] {key} 指向的正文不存在：{rec['file']}")
        else:
            actual = sha(fp.read_text(encoding="utf-8"))
            if actual != rec.get("hash"):
                errors.append(f"[manifest] {key} 正文已被修改，hash 不符（记录 {str(rec.get('hash'))[:8]}… 实际 {actual[:8]}…）")
        if cno(rec.get("file")) != cno(key):
            errors.append(f"[manifest] {key} 与文件 {rec['file']} 章号不一致")
        if rec.get("file") in seen_files:
            errors.append(f"[manifest] 文件 {rec['file']} 被 {seen_files[rec['file']]} 与 {key} 重复引用")
        seen_files[rec.get("file")] = key
        if rec.get("volume") and vol_of(cno(key) or 1, cpv) != rec["volume"]:
            errors.append(f"[manifest] {key} volume 标注 {rec['volume']}，按 {cpv} 章/卷应为 {vol_of(cno(key) or 1, cpv)}")
        if rec.get("status") == "draft":
            warns.append(f"[manifest] {key} 为草稿提交，不计完成")

    # completed vs manifest
    completed = prog.get("completed", [])
    for c in completed:
        if c not in mch:
            errors.append(f"[状态漂移] {c} 在 completed 中但 manifest 无提交记录")
        elif mch[c].get("status") == "draft":
            errors.append(f"[状态漂移] {c} 是草稿提交，不得计入 completed")
    for c, rec in mch.items():
        if rec.get("status", "final") == "final" and c not in completed:
            errors.append(f"[状态漂移] {c} 有正式提交记录但不在 completed 中")

    cur = prog.get("current_chapter", "")
    if cno(cur) is None:
        errors.append("[进度] current_chapter 格式非法")
    elif cur in mch and mch[cur].get("status", "final") == "final":
        errors.append(f"[进度] {cur} 已正式提交但 current_chapter 未前移")

    expect_cur = (cno(completed[-1]) + 1) if completed else 1
    if cno(cur) is not None and cno(cur) < expect_cur:
        errors.append(f"[进度] current_chapter={cur} 落后于已完成章（应为 c{expect_cur:03d}）")

    for n, p in file_nos.items():
        if f"c{n:03d}" not in mch:
            warns.append(f"[未提交] {p.name} 存在但未进 manifest")

    # 时间线
    last = -1
    for row in ledger.get("clock", []):
        d = row.get("cumulative_days", 0)
        if d < last:
            errors.append(f"[时间线] {row.get('chapter')} 累计天数 {d} 小于前一条 {last}（时间倒退）")
        last = max(last, d)

    # 伏笔
    for tid, t in threads.items():
        pl, pr = cno(t.get("planted", "")), cno(t.get("plan_reveal", ""))
        if pl and pr and pr < pl:
            errors.append(f"[伏笔] {tid} 计划回收 {t['plan_reveal']} 早于埋设 {t['planted']}")
        if t.get("status") == "revealed" and not t.get("revealed"):
            warns.append(f"[伏笔] {tid} 状态为 revealed 但未填 revealed 章")

    # 引用
    chars = ledger.get("characters", {})
    for name, item in ledger.get("items", {}).items():
        hd = item.get("holder")
        if hd and hd not in chars:
            warns.append(f"[引用] 物品「{name}」持有者「{hd}」不在 characters 中")
    for name, c in chars.items():
        ls = c.get("last_seen")
        if ls and cno(ls) and file_nos and cno(ls) not in file_nos:
            warns.append(f"[引用] 「{name}」last_seen={ls} 无对应正文")

    # 未完成事务
    pend = root / "state" / "transactions" / "pending.json"
    if pend.exists():
        errors.append("[事务] 存在未完成提交（state/transactions/pending.json），先跑 commit_chapter.py --recover")

    if args.repair:
        fixed = repaired_progress(prog, mch, cfg)
        if fixed != prog:
            (root / "state" / "progress.json").write_text(
                json.dumps(fixed, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"已修复 progress：completed={fixed['completed']} current={fixed['current_chapter']}")
            return report([e for e in errors if not str(e).startswith("[状态漂移]") and not str(e).startswith("[进度]")],
                          warns, args.json)
        print("progress 与 manifest 已一致，无需修复")
        return report(errors, warns, args.json)

    return report(errors, warns, args.json)


def report(errors, warns, as_json):
    if as_json:
        print(json.dumps({"errors": errors, "warns": warns,
                          "summary": {"errors": len(errors), "warns": len(warns)}},
                         ensure_ascii=False, indent=2))
    else:
        if errors:
            print("== ERROR ==")
            for e in errors:
                print(f"  [ERR ] {e}")
        if warns:
            print("== WARN ==")
            for w in warns:
                print(f"  [WARN] {w}")
        print(f"\n合计 ERROR {len(errors)} / WARN {len(warns)}")
        print("结论：" + ("结构或状态不一致，不得提交。" if errors else "结构一致，可进入文本校验。"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
