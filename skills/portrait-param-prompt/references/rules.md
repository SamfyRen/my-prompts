# 规则清单与写法对照

每条规则给出：为什么成立、无效写法、有效写法、取值方法。实测依据来自人物反推的盲评记录（OpenAI ImageGen 外部出图，预注册评分表）。

## 目录

- [一 四层参数化与置信度](#一-四层参数化与置信度)
- [二 比例层：数值、隔离、围栏](#二-比例层数值隔离围栏)
- [三 造型层：区间与整段写入](#三-造型层区间与整段写入)
- [四 神态层：物理件合成](#四-神态层物理件合成)
- [五 质感与色彩](#五-质感与色彩)
- [六 禁用词与不可控项](#六-禁用词与不可控项)
- [七 工具特性与操作规律](#七-工具特性与操作规律)

---

## 一 四层参数化与置信度

把观察结果分成四层，写提示词时各层使用不同句式，避免互相污染。

| 层 | 内容 | 写法 |
|---|---|---|
| 结构层 | 脸型纵横比、下颌宽度、颧骨高度与外扩、眼裂纵横比、眼睑形态、眼距、鼻梁高度与鼻头、唇厚度 | 数值 + 比较关系 + 两侧围栏 |
| 形态层 | 眉眼连接、耳位、颈长、发际线形状、眉形走向 | 相对关系描述 |
| 造型层 | 发型、妆容（眉、眼线、睫毛、腮红、唇色唇质）、肤感呈现 | 作为角色固有设定整段写入，给强度区间 |
| 排除层 | 背景、光源方向与色温、服装、水印与文字、身份与地名信息 | 显式声明排除 |

置信度标注：

- **高**：正脸可直读的纵横比、眼裂比例、唇厚、鼻宽。
- **中**：受透视或姿态影响的颧骨外扩、下颌角、鼻梁高度。
- **低 / 不可解**：单张正面照片里的侧面投影、颌面纵深、鼻尖前突。**标"不可解"，不填数字。** 猜测值一旦写进提示词就会被模型当作测量值执行，错误会被放大。

---

## 二 比例层：数值、隔离、围栏

### 规则 2：比例一律写数值与比较关系，不写形容词

模型不执行形容词，执行**数值 + 比较关系 + 围栏**。形容词会被"向下取整"成模型默认审美。

| 无效 | 有效 |
|---|---|
| `oval face, not round` | `face length to width ratio about 1.32 to 1` |
| `moderate face width` | `cheekbone width to jaw width ratio about 1.15 to 1` |
| `slim jaw` | `jaw width slightly narrower than cheekbone width` |
| `big eyes` | `eye width to height ratio about 2.6 to 1` |

关键是给一个**可以被执行的数**。即使真实值只能粗估，也要给一个明确数并配围栏，而不是给一个模糊档位。

### 规则 3：比例项与其他结构描述隔离

同一段里给出比例数值后，不能再给会反向拉扯该比例的独立强化词。典型失误：给了 `1.45 to 1` 窄长比例，同时又写 `visible jaw angle` / `defined jawline`，下颌被撑宽，比例失效。

写法：

- 正确：`jaw width slightly narrower than cheekbone width, following the overall ratio`
- 错误：`narrow long face` + `strong angular jaw with visible corner`

需要强调下颌角时，写成"可读但不扩张"：`jaw corner readable but not widened`。

### 规则 4：每个关键维度两侧成组围栏

只封一侧，模型会翻到另一侧。实测把"圆脸"封成"不圆"之后直接翻成"过窄过长"。

成组写法（示例）：

```
face length to width ratio about 1.32 to 1,
not wider than 1.20 to 1, not narrower than 1.40 to 1
```

对每个关键维度都给一组：目标值 + 上界 + 下界。重点维度：脸型纵横比、下颌宽度、颧骨外扩、眼裂比例、眼距、唇厚。

### 取值方法

1. 先在照片上目测出可读的比例（用同脸其他部位当标尺，不编造毫米与角度小数）。
2. 目标值给**略强于目测**的数（模型一律向下取整）。
3. 上下界各留 0.05–0.1 的余量，别把围栏收得比目标还紧。
4. 整体比例改动要**一次到位**，小幅微调不响应，代价是可能过冲，靠围栏回收。

---

## 三 造型层：区间与整段写入

### 规则 12：造型层作为角色固有设定整段写入

不要把妆容当噪声剥离、不要写"透过妆容看骨相"。妆容是这个人之所以好看的一部分。把它整段写进角色设定：

```
Her look is a fixed part of her character: a soft matte base, brows filled
with a light brown powder and left soft-edged, a thin brown eyeliner that
follows the lash line without flicking up, lashes coated lightly, a sheer
rose blush placed on the cheekbone, lips in a muted rose with a satin finish.
```

### 规则 5：造型强度给区间，不只给上界

只给上界（`not heavy`、`not strong`）会让模型偏保守，把造型做没。每项都给下界和上界：

| 无效 | 有效 |
|---|---|
| `strong black winged eyeliner` | `eyeliner drawn along the lash line, ending level at the outer corner, length about one fifth of eye width` |
| `not heavy eyeliner` | `eyeliner clearly visible but confined to the lash line, thickness about 1 mm` |
| `dark thick brows` | `brows medium-full, filled with soft powder, edges not sharp` |

不用 `strong` / `dark` / `defined` 这类无刻度词。用**长度、粗细、位置、边缘软硬**四个可执行维度代替。

---

## 四 神态层：物理件合成

### 规则 6：神态拆成物理件

情绪词会被模型合成成夸张表情（`aloof` 被做成"攻击性"）。改成五个物理件：

1. **视线朝向**（规则 7）
2. **上睑压盖量**：虹膜上缘被上睑遮住多少
3. **眼睑张力**（规则 8）
4. **嘴角水平度**：平、微微上扬、下垂
5. **唇闭合度**：闭合、微张露齿、微张不露齿

情绪词只保留最低强度，或不写。

### 规则 7：视线朝向必须显式指定

不写清楚就会漂。实测写 `looking down and to her left` 直接把神态从"冷"变成"忧郁内敛"。

写法：

- 朝镜头：`eyes looking directly into the camera`
- 离开镜头：`eyes looking slightly off camera to her right, head still facing forward`

### 规则 8：眼睑张力单独给

张力决定松弛感、困倦感、警觉感，这是最容易丢的一项。三档：

- `upper lids lifted, alert` — 清醒警觉
- `upper lids half lowered, relaxed` — 松弛
- `upper lids heavy, sleepy` — 困倦

配一张真人照时，先判断她此刻是哪一档，再写。同一张脸换成另一档，人物气质就换了人。

---

## 五 质感与色彩

### 规则 9：质感三件必须拆开写

混写会整段抹平——实测加了"哑光"连带把原图柔和健康的自然光泽一起抹掉。

三件分开：

- 毛孔：`clearly visible pores on the nose and inner cheeks`
- 柔光：`soft natural healthy sheen on the skin, not matte, not oily`
- 镜面高光：`no specular highlight on the nose tip or forehead`

需要"哑光但不枯"时，用 `matte but with a faint healthy glow at the cheekbones`，不要把 `matte` 单独丢进去。

### 规则 10：强色彩污染场景做色值重建

粉色背景、橙色反光、强色温灯会把肤色唇色整体带偏。不要照着画面里的颜色写——那是被污染后的值。

做法：

1. 按中性光重写肤色、唇色、眼白。
2. 显式声明光照：`neutral soft daylight, no colored light, no color cast`
3. 负向封死污染源：`pink background, magenta lighting, pink color cast, colored rim light, orange cast`

### 规则 11：淡妆或素颜时显式写死中性骨相

有浓妆时，妆容会"帮忙"撑住立体度；一旦改成淡妆或素颜，模型会滑向默认美：柔化下颌、抬高鼻梁、拉宽眼距。必须显式反向锁定：

```
jaw corner readable, nose bridge not raised, eye spacing unchanged,
no extra definition added to the cheekbones
```

---

## 六 禁用词与不可控项

### 规则 13：禁用词

`beautiful` / `flawless` / `glamorous` / `stunning` / `model` / `idol` / `perfect symmetry` / `high fashion` / `k-pop` / `instagram face`

这些词会把人物拉向模板化面孔，且与"还原具体的人"直接对冲。

### 已确认不可控项

| 项 | 状态 | 说明 |
|---|---|---|
| 随机痣、随机雀斑、随机小细节 | 不可控 | 负向词对非面部区域无效，多次尝试失败。接受随机出现，不写不封 |
| 毛孔级纹理 | 部分可控 | 只能做到"可见纹理"，做不到毛孔级还原 |
| 小于 4 分的分差 | 不可测量 | 淹没在种子噪声里 |
| 参考编辑的微调 | 不响应 | 改动幅度小于参考图惯性时不执行；该场景应换提示词重生成，不是修图 |

---

## 七 工具特性与操作规律

这些是实测得到、与具体模型绑定但方向稳定的规律：

1. **模型对中档词一律向下取整。** 写 `medium`、`slightly`、`moderate` 会得到比预期更弱的结果。想得到中档效果，要写"偏强 + 围栏"。
2. **能修单项，不能修整体类型。** 眼睛大小、眉的浓度、眼线出不出尾这类局部项，改一次有一次。脸型这类整体比例，一次改到位或不动，中间档无效。
3. **质感类约束容易被忽略。** 毛孔、哑光、光泽这类词在画面里优先级低，需要重复出现或写成具体位置的描述。
4. **参考编辑擅长"保持"、不擅长"微调"。** 任何"在原图基础上轻微调整"的需求都不稳定，重写提示词重生成更可靠。
5. **同一提示词不同种子波动明显。** 实测同提示词两个种子差 4.5 分。所有对比必须两个种子以上，取均值。
