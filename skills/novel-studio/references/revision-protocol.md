# 修订协议（R0–R4）

长篇最怕的不是改，是**改得没记录**。改动必须有编号、有影响面、有判定，才可能在第一百章还立得住。

## 五级修订

| 级 | 用户怎么说 | 落点 | 改正式账 | 要批准 |
|---|---|---|---|---|
| **R0** 创意提议 | "他要是反派的儿子会更有意思" | `ideas/character_ideas.md` 或 `ideas/proposals/` | 否 | 否 |
| **R1** 局部 | "这句改成……" | 正文一处 | 否（无事变动） | 否 |
| **R2** 单章 | "这章后半段重写" | 正文 + 该章审稿 | 视改动 | 否，改完报影响 |
| **R3** 设定 | "把主角缺陷改成偏执" | `bible/` + 受影响章 | 是 | 是 |
| **R4** 重构 | "结局改成他赢了但失去一切" | 主线/弧光/结局 | 是 | 是，且必须先选方案 |

**R0 是最容易被滥用的级别**：允许大量提议，不等于允许偷偷改设定。R0 只能写 `ideas/`。一旦未批准的内容出现在 `bible/`，`validate.py` 报 `[设定] 未经批准被改动`——G1/G2/G3 批准时会把文件 hash 记进 `state/setting_lock.json`，改没改一目了然。

## 判定三层（不再给一张"受影响清单"）

`impact_analysis.py --level R3` 输出三段，每段带依据：

| 判定 | 依据（只用盘上数据） | 处理 |
|---|---|---|
| **必须修改** | 人物在该章出场 + 该章已提交 + 台账有状态（knows/possessions/condition/status）；或命中变更落点（`bible`/`outline`） | 不改必出硬矛盾 |
| **建议修改** | 正文提及但无台账状态，或该章未提交 | 不改也立得住，改了更一致 |
| **可以保留** | 仅审稿/旁证命中 | 明确写"不动"，防止顺手重写 |

判不准的一律落到后两档，并在报告末尾写"语义项需人工确认"。**程序不猜语义**，猜出来的"必须改"会让模型把二十章无谓地重写一遍。

## 执行顺序（R3）

```
1 写变更单：state/revision_requests.json 加一条（status=proposed）
2 跑 impact_analysis --field X --new Y --level R3
3 把三层判定交用户裁决 → 用户批准后 status=approved（模型不得自填）
4 改设定（bible → 人物卡 → 关系矩阵），此时 setting_lock 会失效，属预期
5 逐章改受影响正文：改 → 重取 hash → 重跑 L1/L2/L3 → commit（revision+1）
6 改台账与伏笔（knows/possessions/condition、threads.plan_reveal）
7 重跑 validate + lint；记 state/changelog.md
8 若批准内容与实际改法有偏差，回第 3 步重新裁决，不许"边改边扩权"
```

**顺序不能倒**：先改正文后改设定，等于让正文和设定互相打架，最后两边都不可信。

## 分支（R4 与"想试试别的"）

```
branches/b001_blacken/
├── plan.md      改什么、为什么、预期代价、成功判据
├── state.json   draft / ready / blocked / merged / dropped
└── patch/       只存被改文件（保持相对路径）
```

只存 patch，不复制全量项目——百万字的项目复制一次就漂移。

```bash
python scripts/branch.py <项目> --new b001 --name "第十章黑化" --from R003
python scripts/branch.py <项目> --materialize b001   # 拼临时项目跑 validate
python scripts/branch.py <项目> --diff b001
python scripts/branch.py <项目> --merge b001
python scripts/branch.py <项目> --drop b001          # 目录移到 _dropped_b001，不删
```

合并三条硬规则：

1. 必须 `status=ready`（materialize 且 validate 0 ERROR）；
2. 触及已提交章时自动逐章重提交，`revision+1`，**不推进 `current_chapter`**；
3. 合并前写 `state/transactions/merge_<id>.json` 快照，失败回滚新增文件。

**未选定分支时，正式项目一个字节都不变。** 这是分支存在的意义：让"试试"不付代价。

## 修订时不许做的事

- 不许为了让校验通过而改测试断言、改 Schema、放宽阈值。
- 不许直接手改 `manifest.json` 或 `progress.json` 表示"改完了"。
- 不许在 R1/R2 里顺手改设定——那是 R3，必须重新登记。
- 不许把"重写整章"当成修订手段：先定位是结构、逻辑还是语言问题，只改对应层。
- 不许把未批准的设定写进 `bible/` 再补一张事后批准的 R3 单据。

## 一句话判据

问："这次改动，如果三个月后有人问'为什么这么改'，我能从盘上找出原因吗？"

找得到 → 按上面的流程走。找不到 → 先把原因写进 `revision_requests.json`，再动手。
