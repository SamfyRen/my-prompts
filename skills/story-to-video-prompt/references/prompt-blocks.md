# 生成段提示词装配（F3）

分块结构、FOV 表、标签规则一律以 `seedance-clean` 为准。本文件只回答一个问题：**剧情里的东西，该灌进哪一块。**

## 1. 信息 → 块 的映射表

| 剧情信息 | 进哪一块 | 写法要求 |
|---|---|---|
| 这一幕要完成什么、在哪、谁在场 | `SCENE CONTEXT` | 1–2 句，只写空间与事件，不写主题与情绪 |
| 角色身份与外观 | `ACTIVE REFERENCES` | 圣经锚点逐字贴入 + `100% matches the reference` |
| 空间方位、光来自哪、摄影机在哪侧 | `LOCATION MAP` | 前/中/后景分开写 |
| 关系与权力结构 | `FIRST FRAME / BLOCKING` | 谁站谁坐、两人之间隔着什么、谁的背对门 |
| 因果：因为 A 所以 B | `ACTION` | 写成接连的可见事件，不写成解释句 |
| 情绪 | `PERFORMANCE` | 肌肉、呼吸、眼角、手部；不写 sad/angry |
| 身体的重量、惯性、接触 | `PHYSICS` | 质量对比、接触阴影、液体与颗粒 |
| 光源与曝光 | `LIGHTING` | 光源在哪、方向、是否有介质、曝光落在哪 |
| 调色倾向 | `COLOR GRADE`（强风格才独立成块） | 材质 + 光束 + 构图角色，不列颜色清单 |
| 服装材质与状态 | `WARDROBE` | 材质 + 干湿脏破 |
| 台词、环境声、静默 | `AUDIO` | 台词原文；声画分离时标 `voice off-screen` |
| 跨集连续性 | `POSITIVE LOCKS` | 用正向句复述一次（`the same grey coat, wet shoulders, in every shot`） |

## 2. 分块顺序（固定）

```
SCENE CONTEXT
ACTIVE REFERENCES
LOCATION MAP
FIRST FRAME / BLOCKING
FORMAT MODE
OPTICS
CAMERA
ACTION
PERFORMANCE        (acting 重要时)
PHYSICS
LIGHTING
COLOR GRADE        (强风格时)
WARDROBE           (服装重要时)
AUDIO
STYLE              (技术风格后缀)
OUTPUT SETTINGS    (需钉死规格时)
POSITIVE LOCKS
```

只写本段用得到的块，其余整块删掉（不留空标题）。风格类描述必须落在各自的块里，不许在开头堆一段 style prefix。

## 3. 一个生成段的写法规格

一个生成段 = 一次模型调用，可含多镜。多镜用 `FORMAT MODE` 声明：

- 单镜长镜：`one continuous shot, the camera does not cut on its own.`
- 顺序切镜（不卡时间）：`CUT 1 — … CUT 2 — …`，并锁 `cuts only at the specified points, the camera does not cut on its own.`
- 卡时间多镜：`0.0s to 1.5s — … / 1.5s HARD CUT / 1.5s to 4.0s — …`

段内每镜都要复述焦段（`OPTICS`），并在段末 `POSITIVE LOCKS` 里再确认一次，这是多镜一致性最便宜保险。

## 4. 段边界的三条判据

1. **动作完成**：一个动作的"结果"已出现才切段。不许在伸手的中间断开。
2. **语义结束**：一句台词说完，或一个判断落定。断在句中，下一段的声画会失配。
3. **换场**：空间、时间、视角发生改变时切段，并在下一段开头重建空间（重复 `LOCATION MAP`）。

**禁止**：为了凑满 15 秒 / 30 秒而延长、放慢、重复画面；宁可短，也不硬凑。

## 5. 段的接续（跨段动作）

- 有连续动作时，用上一段的尾帧作为下一段的首帧输入（图生视频），减少跳变。
- 没有尾帧可用时，在下一段 `FIRST FRAME` 显式写清进入状态（`in frame one her hand is already inside the door gap`）。
- 每段结尾必须写清尾态（`ends on: her palm flat against the door, eyes fixed on the corridor`），下一段据此接。

## 6. 台词段的特殊要求

- 有台词的段，`AUDIO` 里写完整原句 + 说话人的可见状态（`speaks without raising her voice, lips barely parting`）。
- 不给正脸但有人声：`her voice comes from off-screen, the frame holds on the listener's face`。
- 一句台词跨两段：前段写前半句，后段写后半句，并在两段都标 `continues the same sentence`——但**不写"同上"**，各段独立把句子写全上下文。

## 7. 交付文件形态

```
<输出目录>/
├── storyboard.md            分镜表 + 节拍表 + 时间轴核对
├── manifest.json            机读母版
└── prompts/
    ├── SEG01.txt            ← 直接投喂
    ├── SEG02.txt
    └── ...
```

`SEGxx.txt` 只放提示词正文，不加标题、不加编号、不加中文注释——任何多余字符都会被模型当成描述的一部分。
