# 连续性台账与状态模型

长篇崩坏 80% 发生在"读者比作者记得更清楚"的地方。台账的唯一目的：让任何事实只有一个出处。

## 四份状态，各管一件事

1.0 的缺陷是 `ledger.json` 也存了 `current_chapter`，与 `progress.json` 构成双重真相。2.0 明确分工，**任何人不得跨文件维护同一事实**。

| 文件 | 唯一职责 | 不存什么 |
|---|---|---|
| `state/config.json` | 项目参数：字数、容差、卷容量、及格线、题材 | 任何状态 |
| `state/progress.json` | 阶段、当前章、已完成列表、门禁状态 | 故事事实 |
| `ledger/ledger.json` | 故事世界的硬事实（时间、地点、持有、知情、信息链、人物动态） | **生产进度**（已删除 current_chapter） |
| `ledger/threads.json` | 伏笔生命周期 | 进度 |
| `ledger/manifest.json` | 章节提交记录：哪些章真正完成、hash、分数、修订次数、final/draft | 故事事实 |

**卷号不存**：`current_volume` 已从 progress 移除，改由 `current_chapter + config.chapters_per_volume` 推导。存两份必然有一天不一致。

**判断一章是否完成，只看 `manifest.json`**，不看"文件是否存在"。文件存在但未提交，视为未完成。

## ledger.json 结构

```json
{
  "meta": { "title": "不成器", "story_clock": "魏王后元十五年，冬十月，第八日入夜" },
  "clock": [
    { "chapter": "c001", "date_text": "十月，第八日", "elapsed": "入夜至夜半",
      "cumulative_days": 7, "location": "鹿鸣传舍" }
  ],
  "characters": {
    "季珩": {
      "status": "alive",
      "location": "鹿鸣传舍",
      "identity_public": "鬼谷末席弟子",
      "identity_secret": ["三年前私放秦谍"],
      "knows": ["卫缭叛门与秦人有关"],
      "does_not_know": ["卫缭之妹已死"],
      "possessions": ["《捭阖》下半卷"],
      "condition": ["无伤"],
      "last_seen": "c001"
    }
  },
  "items": { "《捭阖》下半卷": { "holder": "季珩", "known_by": ["季珩"] } },
  "locations": { "鹿鸣传舍": { "distance": "云梦山二百里" } }
}
```

字段规则：

- `knows` / `does_not_know` 逐条维护。**知情状态是权谋的核心资产**，谁在第几章知道什么，决定后面能不能写"他为什么没反应"。
- `status` 只用 `alive` / `dead` / `missing` / `captive`，不写形容词。
- 缺失填 `null`，不写"未知""待定"——模糊值等于没有值。
- 词表与结构由 `schemas/ledger.schema.json` 校验，`validate.py` 会跑。

## threads.json

```json
{
  "T03": { "type": "mid", "desc": "奏疏上被改的父亲名字", "planted": "c001",
           "plan_reveal": "c013", "revealed": null, "status": "open",
           "payoff_note": "由老仆在抄检时露出破绽引出" }
}
```

`status` 四态：`open` / `revealed` / `dropped` / `overdue`。`dropped` 必须真的在正文里圆一次——悄悄放弃的伏笔，读者会记一辈子。

## 回写顺序（事务化）

每章写完，**按此顺序**回写，中途失败则整章视为未提交：

```
1 正文落盘 chapters/vNN_cNNN.md
2 ledger.json   （clock / characters / items）
3 threads.json  （新埋 / 已收 / overdue）
4 outline/chapters.md （本章实际 logline）
5 manifest.json （写入提交记录）
6 progress.json （completed 追加、current_chapter 前移）
```

前四步是"写事实"，后两步是"改状态"。**顺序不能颠倒**——先改进度后写事实，一旦中断就会出现"进度说写完了，事实没写进去"的漂移。

步骤 5、6 由 `scripts/commit_chapter.py` 一次完成，不要手工改。它是**两阶段事务**：先把目标状态写进 `state/transactions/pending.json`，再依次写 manifest 与 progress 并回读核对；中途中断，pending 保留，用 `commit_chapter.py --recover` 补齐或回滚。

## 三类扩展数据（2.1）

`ledger.json` 多出三个字段，不是装饰：

| 字段 | 作用 | 详细规则 |
|---|---|---|
| `intel[]` | 信息传播链：事实真相与人物理解分开 | `references/information-flow.md` |
| `characters.*.dynamic` | 人物动态状态：生理/心理/认知/信任/计划/资源 | `references/character-state.md` |
| `genre_data` | 题材专属数据（势力/线索/境界/技术/职业约束） | `schemas/genre/<genre>.schema.json` |

`knows` 只记"他知道了什么"，`intel` 记"他怎么知道的、信到什么程度、有没有被改过"。**只有 `knows` 没有 `intel`，就会写出"人物知道一条假消息，却像知道真相一样行动"。**

## 矛盾排查顺序

按此顺序查，后面的错常由前面的错派生：

1. **时间**：累计天数对不对，是否同一时刻出现在两地
2. **位置**：上一章在哪，这一章怎么到的，路程够不够
3. **知情**：此人此刻是否应该知道这件事（最高频错误）
4. **持有物**：东西在谁手上，有没有丢、有没有被看见
5. **身份公开度**：秘密身份是否已暴露，谁知道
6. **称谓**：同一人物在不同人嘴里是否一致，随关系变化是否合理

## 三种最危险的状态

- **复活**：`dead` 的人物出场且未交代。回忆、梦境、书信、传闻、同名者出场**不算复活**，但正文必须显式标注（"三年前，他还活着"／"信里说他已死"）。L1 只报 WARN，由 L2 判定上下文。
- **全知**：角色表现出不该知道的信息。不报错，只让读者觉得"哪里不对"。L2 语义检查（对照 `intel` 的 `received_by` 与 `chapter`）。
- **时间穿越**：`cumulative_days` 倒退，或赶路时间小于 `locations.distance` 要求的最短时间。L1 机检。

## 状态漂移的处理

`python scripts/validate.py <项目>` 检查五处：

1. manifest 每条记录的正文是否存在、SHA-256 是否匹配
2. 记录键与文件名章号是否一致、文件是否被重复引用、volume 是否与章号推导一致
3. `progress.current_chapter` 是否已提交却未前移（当前章还没正文属正常，不算漂移）
4. `manifest` 中 final 的章是否都在 `progress.completed` 里；draft 是否被误计入完成
5. 是否存在未完成事务（`state/transactions/pending.json`）

修法按情形：

| 情形 | 命令 |
|---|---|
| 有未完成事务 | `commit_chapter.py --recover` |
| progress 落后 / completed 错 | `validate.py --repair`（以 manifest 为准，写前打印差异） |
| 正文被改过（hash 不符） | 重跑 L1/L2/L3 → 重新提交，revision 自动 +1 |
| 正文被删 | 先恢复文件；实在没有就回滚该记录（记入 changelog） |

**不要以"我记得写完了"为准**，也不要把 `--repair` 当万能：它只重建 progress，不改 manifest、不造正文。
