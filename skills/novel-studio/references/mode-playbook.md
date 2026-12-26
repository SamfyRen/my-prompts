# 三态工作台（2.2）

`phase` 写在 `state/progress.json`，由 `progress.py --phase` 切换。三态决定**控制强度**，不决定创作水平——同一个模型，在 inception 里可以随口胡说，在 production 里一个字都不能越过门禁。

## 三态职责

| 态 | 一句话 | 用户在这里说的话 |
|---|---|---|
| `inception` 创意探索 | 只聊，不落正式账 | "我想写个男人发现自己其实是别人的记忆" / "他能是反派的儿子吗" |
| `development` 项目定型 | 把聊出来的东西建成能开工的结构 | "世界观再补一下" / "分卷这么切" / "人物卡定稿" |
| `production` 工业化 | 一章一章地生产、校验、提交 | "继续下一章" / "这章重写" / "合稿" |

## 强制强度表

| 动作 | inception | development | production |
|---|---|---|---|
| 聊想法、推翻方案 | 允许 | 允许 | 允许（记 R0） |
| 写 `ideas/` | 允许 | 允许 | 允许 |
| 写 `bible/` `outline/` | **禁止** | 允许（经 G0–G3 批准） | 允许（须走 R3/R4） |
| 写 `ledger/` | **禁止** | 允许 | 随章回写 |
| `validate.py` | 不跑 | 跑，ERROR 阻断 | 跑，ERROR 阻断 |
| `lint.py` | 不跑 | 跑（WARN 不阻断） | 跑，ERROR=0 才许提交 |
| `commit_chapter.py` | **拒绝** | **拒绝** | 唯一入口 |
| 门禁操作 | 只允许 `not_started` | 逐级批准，需材料齐备 | G0–G3 必须 approved |
| 阶段 | G0 | G0–G3 | G4–G7 |

## 切换规则

```
inception ──用户一句"就按这个做"──> development
development ──G0–G3 全 approved──> production
production ──--reason 说明改什么──> development      （会写一条 R3 提案）
production ──禁止──> inception
```

**为什么 production 不能回 inception**：已经提交过正文的项目退回自由态，等于承认"之前写的可以不算"。要试另一种可能，开分支（`branch.py --new`），分支跑通再合并，正式项目的数据历史保持连续。

**为什么退回 development 要一句理由**：这句理由会变成 `state/revision_requests.json` 里的一条 R3 提案（`status=proposed`），从此这次"回头改"有出处、有影响面、可被否决。没有理由的回头，就是偷偷改设定。

## 各态的常见误用

| 误用 | 后果 | 正确做法 |
|---|---|---|
| inception 里直接写了 `bible/characters.md` | 未批准的设定混进基线，后面所有章节都建在沙上 | 写 `ideas/character_ideas.md`，定稿时走 G2 批准 |
| inception 里跑 `commit_chapter.py` | 被拒（脚本会拦），但若绕过脚本手改 manifest，项目就废了 | 不要在 inception 提交任何章节 |
| development 里跳过 G2 直接批 G3 | `progress.py` 拒绝（前置门禁检查） | 老老实实按 G0→G1→G2→G3 |
| production 里改人物卡但不登记 R3 | `validate.py` 报"未经批准写入" | `impact_analysis --level R3` → 批准 → 改 → 重评受影响章 |
| 用 `--phase development` 逃避门禁 | 切回去并不解锁提交，production 的检查在 commit 里 | 逃不掉，没必要试 |

## 三态下的写作方式

- **inception**：像跟编剧聊天。可以说"这个设定有点假"，可以直接推翻上一句。不写章节卡，不评分，不建台账。产出是 `ideas/` 里几条能往下走的候选。
- **development**：开始算账。世界五问要能答，人物卡七字段要齐，故事动力七问要能一句话答，驱动链互换要能看出差别。产出是 G0–G3 四份基线。
- **production**：八步闭环，每章一次。第 1 步只读 L0 切片（`memory.py --slice`），第 8 步只认 `commit_chapter.py`。产出是可交付的正文和可追溯的提交记录。

## 一句话判断自己该在哪一态

问："我现在说的话，如果明天反悔，需要改动已写完的章节吗？"

- 不需要 → 待在 inception，随便聊。
- 需要改设定但还没动正文 → development。
- 已经在改正文了 → production，并且这次改动必须有 R3/R4 编号。
