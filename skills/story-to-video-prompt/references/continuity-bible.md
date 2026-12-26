# 一致性圣经

剧情改编垮掉的地方几乎都在这里：单镜都好看，连起来换了个人、换了光、换了季节。开写第一条提示词之前，先把圣经锁死，全项目不许改。

## 目录
1. 五个锚点
2. 圣经模板
3. 角色锚点写法（60 词上限）
4. 场景方位图
5. 状态连续性（干/湿/脏/破/伤）
6. 跨集与跨场景规则

---

## 1. 五个锚点

| 锚点 | 内容 | 锁在哪 |
|---|---|---|
| 角色 | 年龄 + 骨架 + 当前状态 + 一个独有可见特征 + 动作关键细节 | 每条含该角色的提示词的 `ACTIVE REFERENCES`，逐字复用 |
| 场景 | 前/中/后景各有什么、光从哪来、摄影机在哪一侧 | `LOCATION MAP` |
| 光色 | 一场戏一个色温数值（3200K / 4000K / 5600K / 8500K）+ 一套调色倾向 | `LIGHTING`（+ 强风格时 `COLOR GRADE`） |
| 服装道具 | 材质 + 当前状态，入镜必写 | `WARDROBE` 或 `POSITIVE LOCKS` |
| 时间线 | 剧情内时间与光线、季节、身体状态对应 | 分镜表 + `POSITIVE LOCKS` |

## 2. 圣经模板

```markdown
# <项目名> 一致性圣经 v1

## 角色
| ID | 标签 | 锚点（≤60 词，英文） | 参考图 | 出现集 |
|---|---|---|---|---|
| C1 | @image1 | 34-year-old woman, lean build, shoulder-length dark hair tucked behind left ear, faint scar above right brow, grey wool coat, right hand keeps a cigarette unlit | ref/c1.png | E01–E04 |

## 场景
| ID | 名称 | 前/中/后景 | 光源 | 摄影机侧 | 出现集 |
|---|---|---|---|---|---|
| L1 | 出租屋走廊 | 前景门框 / 中景走廊 / 后景楼梯口 | 走廊顶灯，右后方 | 主体左前方 | E01,E02 |

## 光色
| 场景 | 色温 | 调色倾向 | 介质 |
|---|---|---|---|
| L1 夜 | 3200K | 低饱和青绿阴影、暖肤色高光 | 雾 20% |

## 服装与状态链
| 镜头 | 角色 | 服装 | 干/湿 | 伤/脏 | 道具 |
|---|---|---|---|---|---|
| SH01 | C1 | 灰羊毛外套 | 干 | 无 | 未点燃的烟 |
| SH05 | C1 | 同上 | 肩部雨湿 | 手背划伤 | 烟已落地 |

## 时间线
| 集/场 | 剧情时间 | 光线 | 备注 |
|---|---|---|---|
| E01-S01 | 深夜 23:40 | 仅在室内灯 + 走廊灯 | —— |
```

## 3. 角色锚点写法（60 词上限）

**结构**：年龄 + 骨架/体型 + 当前状态 + 一个独有可见特征 + 动作关键细节（+ 有台词时加声音）。

```
34-year-old woman, lean build, shoulder-length dark hair, faint scar above right brow,
grey wool coat over a black knit, shoulders wet from rain,
right hand holding an unlit cigarette, low steady voice
```

规则：

- **逐字复用**。跨镜只改动作部分，锚点文字一个词都不动。
- **不要长**。超过 60 词，描述会和参考图打架，身份反而漂移。
- **一个独有特征**足够（疤、痣、戒指、缺口耳环）。给三个特征，模型会记错其中两个。
- **参考图只在主体真实入画的镜头打标签**。不在场的镜头挂了标签，模型会硬把它塞进画面。
- 参考图 + 文字必须同时给：图定长相，文字定本镜关键细节（小字、logo、颜色）。

## 4. 场景方位图

用一句话把三层次序写死，跨镜复用：

```
foreground: door frame edge, out of focus, occupying the left 25% of frame;
midground: C1 standing just inside the threshold, facing out;
background: corridor receding to a stairwell, single ceiling lamp 4m away.
Camera on the shadow side, subject's left. Light from right-rear.
```

跨镜只允许改：机位前后、主体位置、门的开合状态。不允许改：前中后景的构成、光源位置、摄影机轴线侧。

## 5. 状态连续性

进入每镜前写清楚，跳变必须有解释：

| 项 | 写法 |
|---|---|
| 干/湿 | `shoulders wet from rain` / `collar still damp, hairline dry` |
| 伤/脏 | `knuckles split and raw` / `blood dried at the hairline, no fresh bleeding` |
| 手持物 | `cigarette still unlit, held between index and middle finger` |
| 服装开合 | `coat open, one button torn off` |

**最常见错误**：上一镜受伤，下一镜脸干净；上一镜淋雨，下一镜头发蓬松。每个镜头都写一次状态，成本很低。

## 6. 跨集与跨场景规则

- **一场戏一个色温**。换场可以换色温，同场不许变。全集有统一调色倾向时写进 `STYLE`。
- **跨集沿用同一份圣经**。新一集只允许改动清单里显式标注"变化点"的项（时间推进、伤情恶化、换装）。改动要写进圣经并注明集号。
- **极端焦段序列（8° / 107°）**：每镜开头复述焦段，段末再确认一次，否则第 3 镜起一致性必崩。
- **屏幕方向**：两人对峙的轴线一旦定下，全集不许翻转（除非刻意制造失衡）。视线方向跨镜必须对得上。
- 分集交付时，第一集结束时导出一份圣经快照；新一集开工先读快照，不重写。
