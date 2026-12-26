#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""初始化长篇小说的项目骨架（2.0）。

2.0 变化：
  - --force 覆盖前自动整项目备份到同级 <项目名>.backup-<时间戳>
  - 区分 total_chapters（全书规划）与 planning_chapters（本次生成章节表）
  - 生成完整状态文件：gates、manifest、decisions、changelog、revision_map

用法:
    python init_project.py <项目根目录> --title "书名" [--genre historical]
                           [--total-chapters 400] [--planning-chapters 33]
                           [--chapter-words 2500] [--chapters-per-vol 33] [--force]
"""

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from string import Template

GENRE_CN = {
    "historical": "历史正剧 / 权谋",
    "romance": "古风言情",
    "xianxia": "玄幻修仙",
    "scifi": "末世科幻",
    "urban": "都市情感",
    "suspense": "悬疑推理",
}

FACTORY = """# 立项书｜$TITLE

> 生成时间：$NOW

## 一、定位

- 题材：$GENRE
- 二级标签：（如 权谋 / 群像 / 复仇）
- 全书规划：$TOTAL_CHAPTERS 章，每章 $CHAPTER_WORDS 字，合计约 $TOTAL_WORDS 万字
- 本次章节表覆盖：第 1–$PLANNING_CHAPTERS 章（滚动生成，不一次写完）
- 更新节奏：（日更 1 章 / 隔日 / 存稿后集中更新）
- 语域：**（白话古风 / 半文半白 / 现代白话，三选一）**
- 比喻密度阈值：1 / ___ 字（按题材定，见 references/prose-voice.md）

## 二、核心卖点

写明"谁、要什么、被什么挡着、代价是什么"，四段缺一不成立。

> 一个 ______ 的 ______，为了 ______，不得不 ______，代价是 ______。

## 三、读者画像

| 维度 | 内容 |
|---|---|
| 主读者 | |
| 阅读场景 | 手机 / 通勤碎片时间 |
| 期待 | |
| 弃书点 | |

## 四、三条铁律的落地

1. 状态只认盘上文件（state/progress.json + ledger/*.json + manifest.json）
2. 硬门禁不确认不推进
3. 一章一提交，看 manifest 判完成

## 五、题材模块

读 `references/genre/$GENRE_KEY.md`。该题材的专属数据结构与 L2 检查项已在该模块中规定，不得省略。
"""

WORLD = """# 世界与规则｜$TITLE

> 依据 `references/world-building.md`。G1 硬门禁：五问可答，无跨朝代混用。

## 借壳声明

借壳：______，改动项：______

## 考据五问

1. 时代锚点：
2. 权力链条：
3. 信息速度：一道旨意到边地需 ___ 日
4. 钱与粮：一石米 ___，七品官年俸 ___
5. 禁忌：

## 约束

- 信息速度（决定阴谋可行性）：
- 后勤（决定战争可行性）：
- 身份（决定发声权）：

## 规则体系（若有超常设定）

- 能做什么：
- 代价是什么：
- 绝对不能做什么：
"""

CHARACTERS = """# 人物｜$TITLE

> 依据 `references/character-system.md`。每人必须有：欲望三层 / 缺陷 / 秘密 / 弧光 / 台词指纹 / 底线。

## 主角

- 姓名：
- 表层欲望：
- 深层欲望：
- 不自知的需求：
- 缺陷（会害死自己什么）：
- 秘密（读者何时知道）：
- 弧光（从哪到哪）：
- 台词指纹（一句话认出是他）：
- 底线（什么情况下会破）：

## 对手

- 正当性（他为什么有理）：
- 与主角的目标冲突：
- 独立时间表（主角不知情时他在做什么）：

## 核心配角

| 人物 | 功能位（镜像/阻力/代价/信息源） | 欲望 | 与主角的关系 |
|---|---|---|---|
"""

RELATIONS = """# 关系矩阵｜$TITLE

> 双向不对称：A 对 B 的依赖 ≠ B 对 A 的依赖。

| 人物 | 对谁 | 欠什么 | 怕什么 | 在骗什么 |
|---|---|---|---|---|
"""

SPINE = """# 主线｜$TITLE

## 一句话主线

______ 为了 ______，不得不 ______，代价是 ______。

## 转折点

| 位置 | 事件 | 改变什么 |
|---|---|---|
| 引发 | | |
| 第一转折 | | |
| 中点 | | |
| 第二转折 | | |
| 高潮 | | |

## 故事动力七问（G3 硬门禁）

1. 主角为什么非做不可（不做的代价）：
2. 如果主角什么都不做，会发生什么：
3. 谁在主动推动冲突：
4. 对手如何反制：
5. 每次成功如何改变下一次冲突的条件：
6. 中段如何产生新问题：
7. 结局如何由人物选择导出：

## 结局形态

选择型 / 代价型 / 认知型 三选一：______
"""

VOLUMES = """# 分卷｜$TITLE

> 每卷必须有独立卷目标与卷末变局。驱动链不可互换。

## v01（第 1–$CHAPTERS_PER_VOL 章）

- 卷目标：
- 卷末变局：
- 驱动链：因为 A，所以 B；B 让 C 变大；C 逼主角选择 D；D 的代价是 E。
- 冲突燃料（筹码/时间/盟友/道德，选一）：
- 对手时间表：
"""

CHAPTERS = """# 章节表｜$TITLE

> 章节卡七项，依据 `references/chapter-design.md`。只规划当前卷，下一卷开写前滚动生成。

| 章 | 叙事目的 | 本章变化（进→出） | 主线推进 | 关系变化 | 核心冲突 | 结构 | 章末悬置 |
|---|---|---|---|---|---|---|---|
"""

DECISIONS = """# 决策记录｜$TITLE

| 日期 | 决策 | 理由 | 替代方案 |
|---|---|---|---|
"""

CHANGELOG = """# 改动记录｜$TITLE

| 日期 | 章/对象 | 类型 | 摘要 |
|---|---|---|---|
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="初始化小说项目")
    ap.add_argument("root")
    ap.add_argument("--title", required=True)
    ap.add_argument("--genre", default="historical", choices=list(GENRE_CN))
    ap.add_argument("--total-chapters", type=int, default=0, help="全书规划章数")
    ap.add_argument("--planning-chapters", type=int, default=33, help="本次章节表覆盖章数")
    ap.add_argument("--chapter-words", type=int, default=2500)
    ap.add_argument("--chapters-per-vol", type=int, default=33)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # 全书规模与本次生成范围必须分开：默认按百万字长篇（400 章）计，章节表只先生成 33 章
    total = args.total_chapters or max(400, args.planning_chapters)
    total_words = total * args.chapter_words // 10000

    if root.exists() and any(root.iterdir()) and not args.force:
        print(f"错误：{root} 已存在且非空。加 --force 覆盖（会自动备份）。", file=sys.stderr)
        return 2

    backup = None
    if root.exists() and any(root.iterdir()) and args.force:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = root.parent / f"{root.name}.backup-{stamp}"
        shutil.copytree(root, backup)
        print(f"已备份至 {backup}")

    for sub in ("bible", "outline", "ledger", "chapters", "review", "state",
                "ideas", "ideas/proposals", "branches", "memory", "memory/summaries"):
        (root / sub).mkdir(parents=True, exist_ok=True)

    sub = dict(TITLE=args.title, NOW=now, GENRE=GENRE_CN[args.genre], GENRE_KEY=args.genre,
               TOTAL_CHAPTERS=total, CHAPTER_WORDS=args.chapter_words,
               TOTAL_WORDS=total_words, PLANNING_CHAPTERS=args.planning_chapters,
               CHAPTERS_PER_VOL=args.chapters_per_vol)

    files = {
        "00_factory.md": FACTORY,
        "bible/world.md": WORLD,
        "bible/characters.md": CHARACTERS,
        "bible/relations.md": RELATIONS,
        "outline/spine.md": SPINE,
        "outline/volumes.md": VOLUMES,
        "outline/chapters.md": CHAPTERS,
        "state/decisions.md": DECISIONS,
        "state/changelog.md": CHANGELOG,
    }
    for rel, tpl in files.items():
        p = root / rel
        if p.exists() and not args.force:
            continue
        p.write_text(Template(tpl).safe_substitute(sub), encoding="utf-8")

    def wj(rel, obj, overwrite=True):
        p = root / rel
        if p.exists() and not (args.force or overwrite):
            return
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

    wj("ledger/ledger.json", {
        "meta": {"title": args.title, "genre": args.genre,
                 "story_clock": "", "created": now},
        "clock": [],
        "characters": {},
        "items": {},
        "locations": {},
    })
    wj("ledger/threads.json", {})
    wj("ledger/manifest.json", {"chapters": {}})

    gates = {}
    for g in [f"G{i}" for i in range(8)]:
        gates[g] = {"state": "not_started", "kind": "hard" if g in ("G0", "G1", "G2", "G3", "G5") else "soft"}

    wj("state/config.json", {
        "title": args.title,
        "genre": args.genre,
        "chapter_words": args.chapter_words,
        "word_tolerance": 0.10,
        "chapters_per_volume": args.chapters_per_vol,
        "metaphor_per_chars": 600,
        "pass_score": 75,
        "deepcheck_from": "",
        "created": now,
    })
    wj("state/progress.json", {
        "project": args.title,
        "phase": "inception",
        "phase_since": now,
        "stage": "G0",
        "current_chapter": "c001",
        "gates": gates,
        "completed": [],
        "pending_confirm": False,
        "last_decision": "",
        "updated_at": now,
    })
    wj("state/revision_map.json", {"changes": []})
    wj("state/revision_requests.json", {})
    wj("memory/events.json", {"updated_at": now, "events": {}})
    wj("memory/inbox.json", {"events": []})
    for rel, head in {
        "ideas/story_ideas.md": "# 故事方向候选\n\n未定稿，不构成正式设定。一条一段，标 {可行 / 待验证 / 已否}。\n",
        "ideas/character_ideas.md": "# 人物灵感\n\n未定稿，不构成正式设定。写清\"如果他是……会怎样\"。\n",
        "ideas/world_ideas.md": "# 世界观碎片\n\n未定稿。要进 bible/ 必须走 development 态批准。\n",
        "ideas/rejected.md": "# 已否决\n\n| 想法 | 否决理由 | 日期 |\n|---|---|---|\n",
    }.items():
        p = root / rel
        if args.force or not p.exists():
            p.write_text(head, encoding="utf-8")
    (root / "state" / "transactions").mkdir(parents=True, exist_ok=True)

    (root / "chapters" / ".gitkeep").touch()
    (root / "review" / ".gitkeep").touch()

    print(f"初始化完成：{root}")
    print(f"  {args.title}｜{GENRE_CN[args.genre]}｜全书 {total} 章 / 本次规划 {args.planning_chapters} 章")
    print(f"  门禁 G0–G7 已建（G0/G1/G2/G3/G5 为硬门禁）")

    # 初始化即自检：Schema 不通就不能声称创建成功
    import subprocess
    vr = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "validate.py"), str(root)],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if vr.returncode != 0:
        print("\n初始化自检未通过，项目不可用：")
        print((vr.stdout or "").strip())
        return 1
    print("  自检通过：五份数据符合 Schema，目录结构完整")
    print("  下一步：补 00_factory.md → 跑 G0 立项")
    return 0


if __name__ == "__main__":
    sys.exit(main())
