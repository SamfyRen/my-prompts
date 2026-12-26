# 五层记忆

百万字连载真正会崩的地方，不是模型"忘性大"，是**加载错了**：该记的没记，记下的又已经过期。

## 五层各管什么

| 层 | 内容 | 何时加载 | 存在哪 |
|---|---|---|---|
| **L0** 当前上下文 | 本章章节卡、上一章退出状态 | 每次必加载 | `outline/chapters.md` + manifest |
| **L1** 近期连续性 | 最近 5 章的详细事件与状态变化 | 每次必加载 | `memory/l1_recent.md`（由 sync 生成） |
| **L2** 关键事件 | 仍 `active` 的 high/mid 事件、后果、关联伏笔 | 每次加载摘要行 | `memory/l2_open.md` + `memory/events.json` |
| **L3** 全书结构 | 主线、分卷目标、弧光、时间线 | 写章前读，规划时读全 | `outline/` |
| **L4** 原始档案 | 全部正文、设定、审稿、历史版本 | **不加载**，按需检索 | `chapters/` `bible/` `review/` |

**五层是五种用途，不是五种压缩率。** L1 不是"L4 的缩写版"，它只装最近五章；L2 不是"更早的摘要"，它装的是**还没结案的事**。

## 折叠不按章节年龄，按"是否还活着"

第 3 章埋的一枚铜符，到第 180 章才回收——它不能因为"太早"被折叠掉。
第 90 章的一顿饭，吃完就没人再提——它不该占 L2 的位置。

所以折叠判据是两条：`status`（active / superseded / void）+ `importance`（high / mid / low）。

| 情况 | 去处 |
|---|---|
| `active` 且 `high` | L2 常驻，直到被回收或被推翻 |
| `active` 且 `mid` | L2 常驻，条目可短 |
| `low` 或已收束 | 只留在 L1 窗口内，滑出窗口后回 L4 |
| `superseded`（被后来的事改写） | 从 L2 撤下，`events.json` 里保留原记录与改写者 |
| `void`（原情节已被删除） | 标 void，不再进任何视图 |

## 三类数据，三种存法

| 类型 | 例 | 存法 |
|---|---|---|
| **硬事实** | 人物死亡、物品归属、谁知道什么 | `ledger/ledger.json` 结构化字段，**不能只靠摘要** |
| **关键事件** | 第一次坦白身份、当众失约 | `events.json` 一条记录 + 原文 trace |
| **叙事细节** | 某场戏里一句有意味的话 | 只在原文，用 `--query` 检索 |

摘要永远只是**索引**，不是事实源。摘要与台账冲突时，以台账为准；台账与原文冲突时，以原文为准。

## 事件记录格式

```json
"E010": {
  "chapter": "c012",
  "type": "relationship_change",
  "participants": ["季珩", "阿芷"],
  "summary": "季珩第一次主动交出半截箭杆",
  "consequences": ["阿芷开始替他遮掩", "关系由交易转为共谋"],
  "related_threads": ["T003"],
  "importance": "high",
  "status": "active",
  "trace": { "file": "v01_c012.md", "quote": "他把箭杆推过去，没有解释。", "locator": "第 3 场" }
}
```

`type` 七类：`plot` / `character_change` / `relationship_change` / `reveal` / `item` / `death` / `institution`。
`trace` 必填，`quote` 必须是正文里逐字存在的片段——程序会去原文核对。

## 三条不许破的规则

1. **只从已提交章提取**。草稿不进记忆。否则被删掉的情节会变成"已经发生的事"，后面所有推理都建在假事实上。
2. **摘要不能脱离原文**。没有 trace 的事件写不进去；改稿后 trace 失效，`--audit` 会报错，须重 sync。
3. **情态不得提升**。原文"他怀疑父亲参与了这件事，但没有证据"，摘要只能写"怀疑"；写成"发现父亲参与"就是篡改事实。`--audit` 会抓这类提升，`--sync` 直接拒收。

## 工作流

```
正文 → L1/L2/L3 审稿 → commit（唯一入口）
                              ↓
                    模型写 memory/inbox.json（提取事件）
                              ↓
                    python scripts/memory.py <项目> --sync
                              ↓
              写 events.json → 刷新 l1_recent.md / l2_open.md
                              ↓
                    python scripts/memory.py <项目> --audit
```

顺序不能提前：**提交之前不许进记忆**。这也是"状态外置"在记忆层的落地——记忆不是模型觉得记住了，而是盘上有记录、且每条都能追回原文。

## 命令

```bash
python scripts/memory.py <项目> --slice            # 本章该加载什么（L0–L4 清单）
python scripts/memory.py <项目> --slice --chapter c007
python scripts/memory.py <项目> --sync             # 收 inbox，写 events，刷新 L1/L2
python scripts/memory.py <项目> --query "箭杆"      # 按关键词找早期事件与原文出处
python scripts/memory.py <项目> --audit            # 结构、trace、情态三项体检
```

`--slice` 的预算是可数的：L0 < 200 字、L1 ≤ 40 行、L2 ≤ 20 行、L3 两三行、L4 只有索引。**加起来不该超过两千字**——超过说明你在用"多读"代替"读对"。
