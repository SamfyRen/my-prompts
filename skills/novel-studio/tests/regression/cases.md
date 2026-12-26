# 回归测试集

2.1 之后的每次改造，都要回答"它有没有把已经正确的东西弄坏"。这里放固定场景，不随项目变化。

分两类：**程序判定**（脚本必须给出确定结果）与**人工判定**（需模型读文本判断）。程序判定的进 `tests/test_regression.py`，人工判定的只在这里写清预期，供每轮压测逐条过。

## 一、程序判定（自动化）

| # | 场景 | 构造 | 预期 |
|---|---|---|---|
| R1 | 基线：两章正常提交 | fixture 项目跑两次 `commit_chapter.py` | 都成功；`validate.py` ERROR 0；manifest 两条 final |
| R2 | 死者出现在回忆里 | `characters.老卒.status=dead`，正文写"三年前，他还活着" | `lint.py` 只报 WARN，不报 ERROR；`validate.py` 不阻断 |
| R3 | 死者出场且无交代 | 同上，正文写"老卒站在廊下，递过一盏茶" | `lint.py` 报 WARN（由 L2 判定是否真为硬伤）；`validate.py` 仍 0 ERROR |
| R4 | 跨卷章号连续 | cpv=3，提交到 c004 | manifest 的 c004 的 `volume` 为 `v02`，c003 为 `v01` |
| R5 | 时间倒退 | `clock` 里后一条 `cumulative_days` 小于前一条 | `validate.py` ERROR「时间倒退」 |
| R6 | 伏笔计划早于埋设 | `threads.T01.planted=c010, plan_reveal=c005` | `validate.py` ERROR「早于埋设」 |
| R7 | 正文被改但未重提交 | 提交后改正文一个字 | `validate.py` ERROR「hash 不符」 |
| R8 | 提交中断后恢复 | 手工留 `pending.json`，manifest 已写、progress 未推进 | `--recover` 补写 progress，pending 被删，history.jsonl 有记录 |
| R9 | 缺章合稿 | 只提交 c001、c003，`chapters` 有缺口 | `assemble.py` 输出首行含「草稿·含缺章」，不得作为正式交付 |
| R10 | 草稿提交不计完成 | `--draft` | manifest `status=draft`；`completed` 不含该章；`--next` 拒绝推进 |
| R11 | 未提交章不得进记忆 | 正文写 c002 但不提交，`memory/inbox.json` 塞一条指向 c002 的事件 | `memory.py --sync` 返回 1，报「未提交」；`events.json` 仍为空 |
| R12 | 分支合并后项目仍合法 | 开 b001 → patch 改 `outline/chapters.md` → materialize → merge | materialize 与 merge 都成功；合并后 `validate.py` 0 ERROR；`merge_b001.json` 快照存在 |

## 二、人工判定（每轮压测逐条过）

这些无法用脚本判定，必须由模型读文本给出结论与证据。

| # | 场景 | 构造 | 预期 |
|---|---|---|---|
| M1 | 假消息被当真 | `intel` 里 `truth=false, tampered=true`，`received_by` 含主角 | 主角按假消息行动，并因此做错一个决定；旁白不替他"其实早就看穿" |
| M2 | 人物只知道表层 | `intel.interpretation` 只到"秦使到了" | 主角不能推出"秦要开战"；若推出，必须有旁证 |
| M3 | 关系变化后行为变化 | `trust.卫缭` 从"中"变"低" | 下一章他对卫缭的称呼、让步、留手都随之变化 |
| M4 | 伤痛与资源延续 | `physical` 记"步行每日不超二十里" | 下一章不出现"一日赶六十里" |
| M5 | 台词风格稳定 | 人物卡 `台词指纹` | 去掉说话人标注仍能认出是谁 |
| M6 | 设定变更的连带 | 改 `季珩.缺陷` | `impact_analysis.py` 列出的章节，逐章检查行为是否仍自洽 |
| M7 | 回滚一章 | 删 c005 重写 | 重写后 c006 的进入状态与 c005 的退出状态一致；manifest revision 递增 |

## 用法

```bash
python -m unittest discover -s tests -p "test_regression.py" -v
```

人工项建议每 20–30 章做一次整卷复盘，逐条写结论（不写"没问题"，写证据）。
