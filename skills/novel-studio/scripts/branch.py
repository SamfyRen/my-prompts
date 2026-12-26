#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分支式创作实验（2.2）。

分支只存 patch（被改的文件），不复制全量项目。materialize 时才把
"正式项目 + patch" 拼到临时目录跑 validate，通过才允许 merge。

merge 触及已提交章节时，自动逐章重提交（revision += 1，不推进 current_chapter）。
任一步失败即按 state/transactions/merge_<id>.json 快照回滚。

用法:
    python branch.py <项目根> --new b001 --name "第十章黑化" [--from R003]
    python branch.py <项目根> --materialize b001
    python branch.py <项目根> --diff b001
    python branch.py <项目根> --merge b001
    python branch.py <项目根> --drop b001
"""

import argparse
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
SKIP = {"branches", "__pycache__", ".git", ".tmp"}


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


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""


def bdir(root: Path, bid: str) -> Path:
    return root / "branches" / bid


def patch_files(root: Path, bid: str):
    pd = bdir(root, bid) / "patch"
    return sorted(p for p in pd.rglob("*") if p.is_file()) if pd.is_dir() else []


def rel_of(root: Path, bid: str, p: Path) -> str:
    return str(p.relative_to(bdir(root, bid) / "patch")).replace("\\", "/")


def new_branch(root: Path, bid: str, name: str, frm: str):
    d = bdir(root, bid)
    if d.exists():
        print(f"错误：分支 {bid} 已存在", file=sys.stderr)
        return 1
    (d / "patch").mkdir(parents=True)
    man = load_json(root / "ledger" / "manifest.json", {"chapters": {}})
    st = {"name": name, "from": frm or "", "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
          "base_manifest_count": len(man.get("chapters", {})), "status": "draft"}
    save_json(d / "state.json", st)
    (d / "plan.md").write_text(
        f"# 分支 {bid}｜{name}\n\n"
        f"- 来自：{frm or '（用户直接提出）'}\n"
        f"- 基线提交数：{st['base_manifest_count']}\n\n"
        "## 改什么\n\n（逐条写：文件 → 改法 → 为什么）\n\n"
        "## 预期代价\n\n（这个方案会让什么变弱）\n\n"
        "## 如何判定成功\n\n（写出可核查的判据，不要写\"更好看\"）\n",
        encoding="utf-8")
    print(f"已建分支 {bid}（{name}）")
    print(f"  改文件放进：{d / 'patch'}（保持相对路径，如 patch/chapters/v01_c010.md）")
    print(f"  跑通再合并：python scripts/branch.py <项目> --materialize {bid}")
    return 0


def materialize(root: Path, bid: str):
    d = bdir(root, bid)
    if not d.exists():
        print(f"错误：分支 {bid} 不存在", file=sys.stderr)
        return 1
    files = patch_files(root, bid)
    if not files:
        print(f"错误：分支 {bid} 的 patch/ 为空，没什么可试", file=sys.stderr)
        return 1

    tmp_root = Path(tempfile.mkdtemp(prefix=f"branch_{bid}_"))
    proj = tmp_root / root.name
    shutil.copytree(root, proj, ignore=shutil.ignore_patterns(*SKIP))
    for p in files:
        rel = rel_of(root, bid, p)
        dst = proj / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)

    # 修订预演：patch 改了已提交章时，临时项目里把 manifest 的 hash/字数同步为新正文，
    # 否则 validate 会以"正文 hash 与记录不符"报错——那正是 merge 后要重提交解决的事。
    mp = proj / "ledger" / "manifest.json"
    if mp.exists():
        man = load_json(mp, {"chapters": {}})
        touched = False
        for p in files:
            rel = rel_of(root, bid, p)
            m = re.fullmatch(r"chapters/v\d+_c(\d{3})\.md", rel)
            if not m:
                continue
            key = f"c{m.group(1)}"
            rec = man.get("chapters", {}).get(key)
            if not rec:
                continue
            body = (proj / rel).read_text(encoding="utf-8")
            rec["hash"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
            rec["words"] = len(re.sub(r"\s", "", re.sub(r"^#.*$", "", body, flags=re.M)))
            touched = True
        if touched:
            save_json(mp, man)

    r = subprocess.run([sys.executable, str(SCRIPTS / "validate.py"), str(proj)],
                       capture_output=True, text=True, encoding="utf-8", cwd=str(SCRIPTS))
    ok = r.returncode == 0
    out = (r.stdout or "") + (r.stderr or "")
    st = load_json(d / "state.json", {})
    st["status"] = "ready" if ok else "blocked"
    st["materialized_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    st["validate"] = "0 ERROR" if ok else "有 ERROR"
    st["tmp"] = str(proj)
    save_json(d / "state.json", st)

    print(f"== materialize {bid} ==")
    print(out.strip()[:1200])
    print(f"\n临时项目：{proj}")
    print("结论：" + ("可合并（--merge）" if ok else "先修 ERROR，再 materialize"))
    return 0 if ok else 1


def diff_branch(root: Path, bid: str):
    files = patch_files(root, bid)
    if not files:
        print("patch/ 为空")
        return 0
    print(f"== diff {bid}（{len(files)} 个文件）==")
    for p in files:
        rel = rel_of(root, bid, p)
        base = root / rel
        a = base.read_text(encoding="utf-8").splitlines() if base.exists() else []
        b = p.read_text(encoding="utf-8").splitlines()
        add = sum(1 for l in difflib.unified_diff(a, b, n=0) if l.startswith("+") and not l.startswith("+++"))
        rm = sum(1 for l in difflib.unified_diff(a, b, n=0) if l.startswith("-") and not l.startswith("---"))
        print(f"  {rel}　+{add} / -{rm}{'（新增文件）' if not base.exists() else ''}")
    return 0


def _affected_committed(root: Path, bid: str):
    man = load_json(root / "ledger" / "manifest.json", {"chapters": {}}).get("chapters", {})
    out = []
    for p in patch_files(root, bid):
        rel = rel_of(root, bid, p)
        m = re.fullmatch(r"chapters/v\d+_c(\d{3})\.md", rel)
        if m:
            key = f"c{m.group(1)}"
            if key in man:
                out.append(key)
    return sorted(set(out))


def merge_branch(root: Path, bid: str, force: bool = False):
    d = bdir(root, bid)
    st = load_json(d / "state.json", {})
    frm = str(st.get("from") or "")
    if re.fullmatch(r"R\d{3}", frm):
        rr = load_json(root / "state" / "revision_requests.json", {})
        rec = rr.get(frm) if isinstance(rr, dict) else None
        if not rec or rec.get("status") not in ("approved", "merged"):
            cur = rec.get("status") if rec else "缺失"
            print(f"拒绝合并：分支来自 {frm}，该修订 status={cur}，须用户批准后才能合并", file=sys.stderr)
            return 1
    if st.get("status") != "ready" and not force:
        print(f"拒绝合并：分支状态 {st.get('status')}，需先 materialize 且 validate 0 ERROR", file=sys.stderr)
        return 1
    files = patch_files(root, bid)
    if not files:
        print("错误：patch/ 为空", file=sys.stderr)
        return 1

    snap = {"branch": bid, "at": datetime.now().strftime("%Y-%m-%d %H:%M"), "files": {}}
    for p in files:
        rel = rel_of(root, bid, p)
        dst = root / rel
        snap["files"][rel] = {
            "exists": dst.exists(),
            "hash": sha(dst),
            "content": dst.read_text(encoding="utf-8") if dst.exists() else None,
        }
    txp = root / "state" / "transactions" / f"merge_{bid}.json"
    save_json(txp, snap)

    for p in files:
        rel = rel_of(root, bid, p)
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)
        print(f"  写入 {rel}")

    targets = _affected_committed(root, bid)
    failed = []
    for key in targets:
        r = subprocess.run([sys.executable, str(SCRIPTS / "commit_chapter.py"), str(root), "--chapter", key],
                           capture_output=True, text=True, encoding="utf-8", cwd=str(SCRIPTS))
        print(f"  重提交 {key}：{'ok' if r.returncode == 0 else 'FAILED'}")
        if r.returncode != 0:
            failed.append((key, (r.stdout or "") + (r.stderr or "")))
    if failed:
        for rel, info in snap["files"].items():
            dst = root / rel
            if info.get("exists"):
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(info.get("content") or "", encoding="utf-8")
                print(f"  已还原 {rel}（快照 {info['hash'][:12]}）")
            elif dst.exists():
                dst.unlink()
                print(f"  已删除新增 {rel}")
        st["status"] = "blocked"
        save_json(d / "state.json", st)
        print("\n合并失败，已按快照回滚新增文件。失败章需人工处理后重试。")
        for key, out in failed:
            print(f"\n[{key}]\n{out.strip()[:600]}")
        return 1

    st["status"] = "merged"
    st["merged_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    st["revision_committed"] = targets
    save_json(d / "state.json", st)
    with (root / "state" / "transactions" / "history.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "action": "merge", "branch": bid, "chapters": targets},
                           ensure_ascii=False) + "\n")
    print(f"已合并 {bid}：{len(files)} 个文件" +
          (f"，修订章 {', '.join(targets)}" if targets else "，无已提交章受影响"))
    return 0


def drop_branch(root: Path, bid: str):
    d = bdir(root, bid)
    if not d.exists():
        print(f"错误：分支 {bid} 不存在", file=sys.stderr)
        return 1
    st = load_json(d / "state.json", {})
    st["status"] = "dropped"
    st["dropped_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    save_json(d / "state.json", st)
    dst = d.parent / f"_dropped_{bid}"
    if dst.exists():
        print(f"错误：{dst.name} 已存在", file=sys.stderr)
        return 1
    d.rename(dst)
    print(f"已放弃 {bid}（目录移至 {dst.name}，未被删除）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="分支式创作实验")
    ap.add_argument("root")
    ap.add_argument("--new")
    ap.add_argument("--name", default="")
    ap.add_argument("--from", dest="frm", default="")
    ap.add_argument("--materialize")
    ap.add_argument("--diff")
    ap.add_argument("--merge")
    ap.add_argument("--drop")
    ap.add_argument("--force", action="store_true", help="跳过 ready 检查（不推荐）")
    args = ap.parse_args()
    root = Path(args.root).expanduser().resolve()

    if args.new:
        return new_branch(root, args.new, args.name or args.new, args.frm)
    if args.materialize:
        return materialize(root, args.materialize)
    if args.diff:
        return diff_branch(root, args.diff)
    if args.merge:
        return merge_branch(root, args.merge, args.force)
    if args.drop:
        return drop_branch(root, args.drop)
    print("错误：需 --new / --materialize / --diff / --merge / --drop 之一", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
