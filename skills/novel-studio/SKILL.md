---
name: novel-studio
description: 长篇连载小说的工业化创作工作台，覆盖立项诊断、世界考据、人物系统、故事动力、百万字结构、章节与场景设计、单章生产、三层质量校验、连续性台账、版本与影响管理、合稿导出。当用户要求写小说/开新书/写长篇连载/续写下一章/批量更新、要求做世界观设定、人物设定、分卷大纲、故事动力设计、章节拆解、场景设计、伏笔规划、审稿评分、改写某章、去 AI 味、设定变更影响分析、合稿成书或导出 Word，或给出一个主题、一个想法、一段调整意见希望据此推进整部小说时使用。默认适配东方古装、历史正剧、权谋、古风言情，并通过 genre 模块支持悬疑、玄幻、科幻、都市题材。
---

# Novel Studio 2.2（创作 + 工业双引擎）

把小说创作从"一次生成"变成**有状态、有门禁、可校验、可恢复、可分支**的创作系统。

2.2 在 2.1 的可靠性地基上加四件事：**三态工作机制**（灵感期不被工业流程打断）、**R0–R4 修订与分支**（改设定不必全篇重写）、**五层记忆**（百万字不靠"我记得"）、**L2 深查四节**（程序管确定性，模型管语义，各管一段）。

## 三条铁律

1. **状态外置**：世界状态只认盘上的文件。任何"我记得上一章……"的推断视为 bug。
2. **门禁前置**：上游未 `approved`，不写下游。硬门禁不靠默认值蒙混。
3. **单章提交**：一章一事务，提交只认 `manifest.json` 的记录。文件存在 ≠ 章节完成。

## 三态：按风险决定控制强度

工业级不等于每一步都严格。**控制强度跟着任务风险走**，不跟着流程走。

| 态 | 用户此刻在干什么 | 能做什么 | 不能做什么 |
|---|---|---|---|
| `inception` 创意探索 | "我想写一个……" "如果他是反派的儿子会怎样" | 自由讨论、推翻重组、拆混合方案、写 `ideas/` | 不写 `ledger`、不批门禁、不提交正文、不跑全量校验 |
| `development` 项目定型 | "就这个方向，把设定搭起来" | G0→G3、建立 `bible/` 与 `outline/`、出决策单 | 不能提交正文（还没到生产） |
| `production` 工业化生产 | "继续下一章" | 八步闭环、三层审稿、提交、修订、分支 | 不能回到 `inception`（会毁掉已建立的基线） |

```bash
python scripts/progress.py <项目> --phase development --reason "方向已定，开始搭设定"
python scripts/progress.py <项目> --phase production --reason "G3 已批准，开写"
```

- `inception → development → production` 单向推进。`production → inception` 被拒。
- `production → development` 需 `--reason`，并自动记一条 R3 提案（退回去改设定是要留痕的）。
- `--next`（查能不能进下一章）只在 `production` 有效。
- 探索期的产物落在 `ideas/`（故事方向 / 人物 / 世界观 / 已否决），**不是** `bible/`。写进 `bible/` 等于宣称"这是正式设定"，`validate.py` 会用设定锁抓出来。

**这句话要记住**：用户随口提一个想法，你该接着聊，不该立刻改人物卡。用户正式批准一个转折，才该启动影响分析与修订。

## 修订：R0–R4 与分支

改，是长篇的常态；改得没记录，才是灾难。

| 级 | 触发 | 落点 | 要批准 |
|---|---|---|---|
| R0 创意提议 | "他要是……会更有意思" | `ideas/` | 否 |
| R1 局部 | "这句改成……" | 正文一处 | 否 |
| R2 单章 | "这章后半段重写" | 正文 + 审稿 | 否，改完报影响 |
| R3 设定 | "把主角缺陷改成偏执" | `bible/` + 受影响章 | 是 |
| R4 重构 | "结局改成……" | 主线/弧光/结局 | 是，且先选方案 |

**绝不做这件事**：因为用户改了一个人物设定，就重写前面二十章。影响分析给三层判定——

- **必须修改**：人物在该章出场 + 该章已提交 + 台账有状态；或命中变更落点
- **建议修改**：正文提及但无台账状态，或该章未提交
- **可以保留**：仅审稿/旁证命中 → 明确写"不动"

想试别的方案时开分支，正式项目一个字节都不变：

```bash
python scripts/branch.py <项目> --new b001 --name "第十章黑化"
python scripts/branch.py <项目> --materialize b001   # 拼临时项目跑 validate
python scripts/branch.py <项目> --merge b001         # 触及已提交章则逐章重提交
python scripts/branch.py <项目> --drop b001
```

细节见 `references/revision-protocol.md`。

## 执行边界（最重要的一节）

模型没有天然的"强制执行"能力。以下操作，做不到就报告，**不许用叙述代替动作**。

| 操作 | 要求 | 禁止 |
|---|---|---|
| 读文件 | 实际读取并确认成功 | 凭对话记忆续写 |
| 写文件 | 实际写入并回读核对 | 用"已更新"代替写入 |
| 跑脚本 | 实际执行，看退出码与输出 | 假装跑过、只说"已校验通过" |
| 更新台账 | 写完回读一次 | 只写不验 |
| 用户确认 | 区分"建议 / 接受 / 批准"，只有批准才改门禁状态 | 把沉默当同意 |
| 无法执行 | 说明哪一步没做、为什么、卡在哪 | 假装完成 |

**两条不可协商的落地规则**

- 章节是否完成，只能由 `commit_chapter.py` 判定。禁止手改 `progress.json` 的 `current_chapter`、`completed` 或 `manifest.json` 来"表示完成了"。
- 正式模式没有 `--force`、`--skip-review`、`--score`。分数由程序从审稿报告计算，不接受自报。

## 数据契约

所有脚本的默认值只有一个来源：`state/config.json`。禁止各脚本自带一套默认值。

```json
{ "title": "书名", "genre": "historical", "chapter_words": 2500,
  "word_tolerance": 0.10, "chapters_per_volume": 33,
  "metaphor_per_chars": 600, "pass_score": 75 }
```

七份数据文件，各管一件事，同一事实只在一处维护。

| 文件 | 唯一职责 |
|---|---|
| `state/config.json` | 项目参数（字数、容差、卷容量、及格线、题材、`deepcheck_from`） |
| `state/progress.json` | **态与进度**：`phase`、阶段、当前章、已完成、门禁（进度唯一真相） |
| `ledger/ledger.json` | 故事硬事实：时间、地点、持有、知情、人物动态、信息链（**不含生产进度**） |
| `ledger/threads.json` | 伏笔生命周期 |
| `ledger/manifest.json` | 章节提交记录：file、hash、字数、分数、修订号（**完成唯一依据**） |
| `memory/events.json` | 关键事件索引：每条带 `trace`（章节文件 + 原文引句），摘要不得脱离原文 |
| `state/revision_requests.json` | 修订请求 R0–R4：级别、影响面、三层计划、状态 |

`state/setting_lock.json` 不是数据，是**校验用的锚**：G1/G2/G3 批准时记下设定文件 hash，之后改动必须能在 `revision_requests.json` 找到出处，否则 `validate.py` 报「未经批准被改动」。

**卷号不存储**，由 `current_chapter + config.chapters_per_volume` 推导（`v{(n-1)//cpv+1}`）。存两份必然打架。

结构由 `schemas/*.json` 定义，题材专属数据由 `schemas/genre/<genre>.schema.json` 定义。校验器支持 `type/required/properties/additionalProperties/items/enum/pattern/minLength/maxLength/minimum/maximum`，不支持 `$ref/allOf/anyOf/oneOf/format`（写 Schema 时不得使用）。

## 项目结构

```
<项目>/
├── 00_factory.md           立项书（含语域、字数阈值、线配比）
├── bible/
│   ├── world.md            时代、制度、器物、禁忌、规则体系、考据可信度
│   ├── characters.md       人物卡（欲望三层/缺陷/秘密/弧光/台词指纹/底线）
│   ├── relations.md        关系矩阵（双向不对称）
│   └── research-log.md     考据条目：结论 + 来源 + A/B/C 可信度
├── outline/
│   ├── spine.md            主线 + 转折点 + 故事动力七问
│   ├── volumes.md          分卷表（含驱动链）
│   └── chapters.md         章节表（章节卡七项）
├── ledger/
│   ├── ledger.json         世界事实（含 genre_data / intel / characters.dynamic）
│   ├── threads.json        伏笔
│   └── manifest.json       提交记录
├── chapters/
│   └── v01_c001.md         正文（卷_章；章号全书连续，v01 到 c033，v02 从 c034 起）
├── review/
│   ├── c001_review.md      L2 八问 + L2 深查四节 + L3 六维（含正文 hash）
│   └── v01_report.md       卷末体检
├── ideas/                  ★ 灵感存货，未定稿，不构成正式设定
│   ├── story_ideas.md  character_ideas.md  world_ideas.md  rejected.md
├── branches/               ★ 分支实验，只存 patch
│   └── b001/ (plan.md, state.json, patch/)
├── memory/                 ★ 五层记忆的落点
│   ├── events.json         L2 事件索引（E001…，每条带 trace）
│   ├── inbox.json          模型待写入的事件（sync 后清空）
│   ├── l1_recent.md        最近 5 章摘要（sync 生成，勿手改）
│   └── l2_open.md          仍 open 的 high/mid 事件（sync 生成）
└── state/
    ├── config.json         项目参数（含 deepcheck_from）
    ├── progress.json       三态 + 阶段 + 进度 + 门禁
    ├── decisions.md        重大决策记录
    ├── changelog.md        改动记录
    ├── revision_map.json   设定变更影响图
    ├── revision_requests.json  ★ 修订请求 R0–R4
    ├── setting_lock.json   ★ 设定文件批准 hash（校验锚）
    └── transactions/
        ├── pending.json    未完成提交（存在即表示上次提交中断）
        └── history.jsonl   提交、恢复、分支合并日志
```

用 `scripts/init_project.py` 生成。它写完后会自跑 `validate.py`，**自检不过即初始化失败**。

## 门禁

八阶段。每个门禁有两个属性：**kind（hard/soft）** 与 **state（六态）**。

```
not_started → in_progress → awaiting_review → approved
                    ↑              ↓
                    └── revision_required ←──┘
任何阶段可被 blocked（前置条件缺失）
```

| 阶段 | 内容 | kind | 通过判据 |
|---|---|---|---|
| G0 立项 | 卖点、读者、篇幅、语域、阈值 | hard | 卖点四段成立 |
| G1 世界 | 考据（A/B/C 分级）、制度、器物、规则三问 | hard | 五问可答，无跨朝代混用 |
| G2 人物 | 人物卡、关系矩阵、反派正当性 | hard | 每张卡字段齐全 |
| G3 结构 | 分卷、驱动链、章节表、故事动力七问 | hard | 七问可答，驱动链不可互换 |
| G4 单章 | 八步闭环，逐章 | soft | L1 清零 + L2 无未处置项 + L3 ≥ pass_score |
| G5 卷末 | 节奏、回收率、变局 | hard | 五项达标 |
| G6 全稿 | 三层审查：结构 / 人物 / 语言（硬伤已由 L1 全量扫描） | soft | 清单执行完毕 |
| G7 导出 | 合稿、完整性检查 | soft | 无缺章、无重复 |

**批准不是一句话**：`progress.py --gate Gn approved` 会先查前置门禁与材料（G1 查 world 五问、G2 查人物卡七项与关系矩阵、G3 查 spine 七问与驱动链、G5 查卷末报告），缺一项就拒绝。`--set-stage` 同样不许跳过硬门禁。

**硬门禁不自动推进**：用户未批准时停在 `awaiting_review`，说明"等待"或"按草案推进，风险自负"。软门禁可按默认值推进，但记 `pending_confirm: true`。这不是矛盾——区别在于是不是"决策"。

## 单章生产（八步）

不可跳步。

**1 读切片**：只读本章用得到的——涉及人物的卡段、前 3 章 logline、临期伏笔、相关台账字段、本章章节卡。禁止重读全目录、全量载入 bible。

**2 章节设计书（七项）**：叙事目的、本章变化（进→出）、主线推进、关系变化、核心冲突、章节结构、章末悬置。

**3 场景拆解（九项）**：时空、视角、实际在场者／影响场景的缺席者／信息关系、各自目标、戏剧功能、行动线、转折、变化、退出状态。简单章一场戏即可，复杂章必须拆。

**4 逐场景写正文**：按场景卡写。默认字数取 `config.chapter_words`，容差取 `word_tolerance`。

**5 章节组装**：检查时间连续、空间可移动、视角不串、节奏有起伏、悬置落在末 100 字。

**6 三层审稿，逐层停止**。

顺序不可颠倒，也不可一次全做完再统一报分：

| 层 | 谁做 | 通过条件 | 不通过时 |
|---|---|---|---|
| L1 | 程序 `lint.py` | ERROR = 0 | 停，改文本；不进 L2 |
| L2 | 模型：八问 + **深查四节**（连续性/人物/因果/信息） | 八问全有结论，无未处置的"否"；四节齐全，无 FAIL，WARN 均有处置 | 停，改设计或文本；不进 L3 |
| L3 | 模型六维评分 + 证据 | 六维齐全、证据可查、总分 ≥ pass_score 且无单项 <60 | 回第 2 步查设计，**不许磨字句硬救** |

审稿报告必须能被程序解析（否则提交必被拒）：

```
正文 hash: <64 位 sha256，用 commit_chapter.py --hash cNNN 取>

## L2 八问
| # | 问题 | 结论 | 证据 |
| 1 | 动机可推 | 是/否/不适用 | 引正文原句 + 一句判断 |

## L2 深查
### 连续性
| 检查项 | 结论 | 证据 | 处置 |
|---|---|---|---|
| 时间连续 | PASS | “十月第九日”与 c002 衔接 | — |

### 人物 / ### 因果 / ### 信息
（同上四栏表，各至少一行）

## L3 评分
| 维度 | 分数 | 证据 |
```

L2 结论为"否"时，证据列必须写「处置：……」说明怎么改或为何可接受。

**深查四节由程序解析**：缺节、结论不是 PASS/WARN/FAIL/N/A、FAIL、或 WARN 未写处置 → 直接拒收。这是把"审查"从一句感慨变成可核查结论的地方。各节判据见 `references/quality-check/`。

`config.deepcheck_from` 之前的旧章豁免深查（迁移时自动设为第一个未提交章），从该章起强制。

**7 定向修订**：结构问题改卡，语言问题改句。不许用润色解决结构问题。

**8 提交（唯一入口）**。

```bash
python scripts/commit_chapter.py <项目根> --chapter c001
```

它按八项硬条件校验：五份 Schema、G0–G3 approved、章号等于 current_chapter、L1 零错、审稿存在且正文 hash 一致、L2 八问齐、L3 六维齐且达标、`ledger.clock` 已记录本章。全过才写 `pending.json`，再依次写 manifest 与 progress 并回读核对。任一环节失败，本章不算完成，pending 保留待恢复。

### 批量上限

连续不超过 3 章，每 3 章一次体检。写完 3 章必须停：查第 3 章质量是否较第 1 章下滑，下滑则回滚重写。

## 事务与恢复

| 情况 | 动作 |
|---|---|
| 提交中被中断（存在 `pending.json`） | `commit_chapter.py --recover`，按已完成步骤补齐或回滚 |
| progress 落后于 manifest | `validate.py --repair`（以 manifest 为准重建，写前打印差异） |
| 正文被改但未重提交 | `validate.py` 报 hash 不符；重跑 L1/L2/L3 后重新提交，revision 自动 +1 |
| 只想留档不计完成 | `commit_chapter.py --chapter cNNN --draft`（status=draft，不推进、不计 completed） |
| 设定被改但没有修订记录 | `validate.py` 报「未经批准被改动」；补 R3 单据交用户裁决，或还原文件 |
| 分支合并失败 | 按 `state/transactions/merge_<id>.json` 快照还原/删除，分支置 `blocked` |
| 记忆 trace 失效（改稿后） | `memory.py --audit` 报错；重做该章审稿并重 sync |

发现漂移一律**先修再写**。带着未完成事务进入下一章，是长篇崩坏的起点。

## 五层记忆

百万字真正会崩的地方，不是"忘性大"，是**加载错了**。

| 层 | 内容 | 何时加载 | 存在哪 |
|---|---|---|---|
| L0 | 本章章节卡 + 上一章退出状态 | 每次 | `outline/chapters.md` + manifest |
| L1 | 最近 5 章的详细事件 | 每次 | `memory/l1_recent.md`（sync 生成） |
| L2 | 仍 `active` 的 high/mid 事件与后果 | 每次（摘要行） | `memory/l2_open.md` + `events.json` |
| L3 | 主线、分卷目标、弧光、时间线 | 写章前 | `outline/` |
| L4 | 全部正文、设定、审稿、历史版本 | **不加载**，按需检索 | `chapters/` `bible/` `review/` |

**折叠不按章节年龄，按"是否还活着"**：第 3 章埋的铜符到第 180 章才回收，它不能因为"太早"被折掉；第 90 章的一顿饭吃完就没人提，它不该占 L2 的位置。判据是 `status`（active / superseded / void）+ `importance`（high / mid / low）。

三条不许破：

1. **只从已提交章提取**。草稿进记忆，等于把后来删掉的情节当成既成事实。`--sync` 会拒收未提交章。
2. **摘要不能脱离原文**。每条事件必带 `trace`（文件 + 逐字引句），程序去原文核对；改稿后 `--audit` 报错，须重 sync。
3. **情态不得提升**。原文"他怀疑父亲参与"，摘要只能写"怀疑"；写成"确认"就是篡改事实，`--sync` 直接拒收。

```bash
python scripts/memory.py <项目> --slice            # 本章该加载什么（含预算字数）
python scripts/memory.py <项目> --sync             # 收 inbox → 写 events → 刷新 L1/L2
python scripts/memory.py <项目> --query "箭杆"      # 找早期事件与原文出处
python scripts/memory.py <项目> --audit            # 结构 / trace / 情态三项体检
```

顺序固定：**commit → 提取事件 → sync → audit**。提交之前不许进记忆。

## 上下文切片协议

Token 是预算。开写前必须能回答："这次读的，没有一样是本章用不上的。"

禁止：读 `chapters/` 全目录；全量载入 bible；靠对话历史续写。出现即流程故障，停下来改流程。

## 断点续作

1. `python scripts/validate.py <项目根>`：有 ERROR 先修（事务 → `--recover`；漂移 → `--repair`）
2. 读 `progress.json` 的 `current_chapter`，读该章章节卡
3. 从八步的**第 1 步**开始

不重读历史正文，不重新讨论已定设定。

## 汇报节奏

| 节点 | 内容 | 长度 |
|---|---|---|
| 单章完成 | 章号 + 字数 + L1 结果 + L3 分数 + 一句话剧情 | ≤3 行 |
| 每 3 章 | 三章走向 + 告警 + 下一步 | ≤10 行 |
| 卷末 | 体检报告 + 三条修正指令 | 1 页 |
| 门禁点 | 决策单，等一句裁决 | 1 页 |

每次汇报必须带"下一步动作"，让用户随时可以叫停。

## 用户指令路由

| 用户说 | 走哪条路 |
|---|---|
| "我想写一个……"、随口一个想法、推翻重组 | `inception`：接话、追问、拆方案，产物写 `ideas/`，**不动台账、不批门禁** |
| "就这个方向，把设定搭起来" | 切 `development`，走 G0→G3；硬门禁点各出决策单，不擅自 approved |
| "继续"、"下一章" | 断点续作 → 八步（须 `production`） |
| "一次多写几章" | 八步循环，每 3 章体检，超 3 章须确认 |
| "第 N 章太拖／人物不对" | 先定层（结构/逻辑/语言），再定范围（段/章/连带），改完重跑 L1 与 L3，重新提交 |
| "把主角改成偏执"（设定变更） | 记 R3 → `impact_analysis.py --level R3` → 三层判定交用户裁决 → 批准后按序执行 → 记 `revision_map.json` |
| "我想试试另一种走向" | 开分支（`branch.py --new`），跑通再让用户选；未选定前正式项目不动 |
| "看看写得怎么样" | 只出审稿（L1/L2/L3 + 深查四节），不改稿 |
| "合稿／导出" | `assemble.py`；有缺章或未提交章会插草稿标记，禁止当正式交付 |

调整意见先翻译成"具体动作 + 影响范围"再动手。"节奏慢"不等于全篇加速，可能是信息密度不足，也可能是悬置失效。

## 脚本

全部零依赖（仅标准库），Python 3.8+。

```bash
python scripts/init_project.py <项目根> --title "书名" --genre historical
python scripts/migrate_v22.py <项目根>              # 2.1→2.2：备份 + 补 phase / lock / memory
python scripts/validate.py <项目根>                 # Schema + manifest + 设定锁 + 状态一致
python scripts/validate.py <项目根> --repair        # 以 manifest 重建 progress
python scripts/lint.py <项目根> --chapter c001      # L1 文本校验（字数读 config）
python scripts/lint.py <项目根> --all
python scripts/progress.py <项目根>                 # 三态、进度、门禁、卷号推导
python scripts/progress.py <项目根> --phase production --reason "G3 已批准"
python scripts/progress.py <项目根> --gate G3 approved
python scripts/progress.py <项目根> --next          # 只检查，不推进（仅 production）
python scripts/commit_chapter.py <项目根> --hash c001
python scripts/commit_chapter.py <项目根> --chapter c001
python scripts/commit_chapter.py <项目根> --recover
python scripts/assemble.py <项目根> --out 合稿.md
python scripts/impact_analysis.py <项目根> --field "季珩.缺陷" --new "偏执" --level R3
python scripts/branch.py <项目根> --new b001 --name "第十章黑化" --from R003
python scripts/branch.py <项目根> --materialize b001
python scripts/branch.py <项目根> --merge b001
python scripts/memory.py <项目根> --slice
python scripts/memory.py <项目根> --sync
python scripts/memory.py <项目根> --audit
```

`validate.py` 查**结构与完整性**（JSON 合法、文件存在、hash 匹配、键与文件对应、状态一致、事务残留、设定锁是否被绕过）；`lint.py` 查**文本**（字数、越界句式、陈词模式）。两者 ERROR 都阻断提交。

## 回归测试

```bash
python -m unittest discover -s tests
```

用例分两层：

- `tests/regression/cases.md`：固定场景 R1–R10（程序判定）与 M1–M7（人工判定），改完任何模块都逐条过。
- `tests/fixtures/historical/project.json`：回归基线项目，声明章号与卷容量；正文由 `_util` 派生，避免正文与脚本口径双份维护。

**动了契约就要同时改 fixture 与 cases，不许只改测试让它变绿。** 测试全绿是改造的下限，不是完成证明。

## 参考文件

按需加载，不要一次全读。

| 文件 | 何时读 |
|---|---|
| `references/mode-playbook.md` | 三态怎么切、每态说什么做什么、越界信号 |
| `references/intake.md` | G0 |
| `references/world-building.md` | G1，考据分级与 research-log |
| `references/character-system.md` | G2 |
| `references/story-engine.md` | G3，引擎类型与七问、三层约束 |
| `references/structure.md` | G3，分卷与章节表 |
| `references/chapter-design.md` | G4 第 2–3 步，章节卡与场景卡 |
| `references/scene-craft.md` | G4 第 4 步，场景写作 |
| `references/prose-voice.md` | 语域校准、机械重复识别、题材阈值 |
| `references/continuity.md` | 台账字段、回写事务、漂移处理 |
| `references/information-flow.md` | 谁知道什么、通过谁、信到什么程度（权谋/悬疑必读） |
| `references/character-state.md` | 人物动态状态：生理/心理/认知/关系/行为/资源 |
| `references/review-rubric.md` | 六维评分、卷末体检 |
| `references/quality-check/l1-structural-check.md` | L1 能查什么、不能查什么 |
| `references/quality-check/l2-continuity-check.md` | 深查·连续性六项 |
| `references/quality-check/l2-character-check.md` | 深查·人物五项 |
| `references/quality-check/l2-causality-check.md` | 深查·因果五项 |
| `references/quality-check/l2-information-check.md` | 深查·信息五项 |
| `references/quality-check/l3-literary-check.md` | L3 六维与一票否决 |
| `references/quality-check/correction-protocol.md` | 发现问题后处置怎么写、复查顺序 |
| `references/memory-architecture.md` | 五层记忆、事件索引、摘要情态规则 |
| `references/revision-protocol.md` | R0–R4、三层判定、分支、回滚 |
| `references/genre/historical.md` | 历史正剧/权谋（默认） |
| `references/genre/suspense.md` | 悬疑推理 |
| `references/genre/romance.md` | 古风言情 |
| `references/genre/xianxia.md` | 玄幻修仙 |
| `references/genre/scifi.md` | 科幻末世 |
| `references/genre/urban.md` | 都市情感 |
