# 提示词模板

三种交付形态。默认交付 A（自然语言完整版），需要对照调试时再给 B 和 C。

---

## A 自然语言完整版（默认）

按顺序填，不要调换段落顺序——段落顺序本身在暗示模型优先级。

```
Vertical 4:5 portrait, portrait framing. Photorealistic head-and-shoulders
photograph of an original fictional woman, not resembling any real person.

Face structure: face length to width ratio about [X] to 1, not wider than
[上界] to 1, not narrower than [下界] to 1. Cheekbone width to jaw width
ratio about [X] to 1; jaw width slightly narrower than cheekbone width,
following that ratio, jaw corner readable but not widened. Cheekbones
[facial plane 描述], not protruding laterally beyond the [X] ratio.
Eye width to height ratio about [X] to 1. Eye spacing about [X] eye widths.
Nose bridge [高度描述], nose tip [形状描述], nose width about [X]. Upper
lip and lower lip thickness about [X], overall lip fullness [描述].

Her look is a fixed part of her character: hair [长度/分缝/质感/发色范围];
brows [浓度区间 + 边缘软硬 + 走向]; eyeliner [位置 + 长度 + 粗细 + 出尾方
向]; lashes [浓度]; blush [位置 + 浓度 + 色相区间]; lips [色相区间 + 质感
+ 光泽度]. Skin: clearly visible pores on the nose and inner cheeks, soft
natural healthy sheen, no specular highlight on the nose tip or forehead,
[中性肤色描述].

Expression: eyes looking [直接看向镜头 / 略微离开镜头朝她的左/右], upper
lids [lifted / half lowered / heavy], lid covers the top of the iris by
about [X], mouth corners level, lips [闭合 / 微张露齿 / 微张不露齿]. No
exaggerated emotion.

Lighting and background: neutral soft daylight, no colored light, no color
cast. [背景描述，保持中性]. Wearing [服装描述].

Negative: no plastic skin, no over-smoothing, no symmetrical template face,
no heavy contouring, no wing above the lash line, no glossy lipstick, no
colored rim light, no text, no watermark, no logo.
```

填法：

- 所有 `[X]` 都是被测照片的数值，换成新照片时**只换这些**。
- 所有 `[上界]/[下界]` 成对出现，不许只填一侧。
- 造型层整段照写，不要因为"照片里妆很淡"就删掉整段——写"薄、柔、边界不清"而不是留空。

---

## B 标签权重版（调试用）

需要精确定位某一项时用。每行一项，权重 1.0–1.4，**不要超过 1.4**，超过会撕裂画面。

```
[主体] original fictional woman, photorealistic portrait, 4:5
[结构] face ratio 1.32:1 ::1.3
[结构] jaw narrower than cheekbone ::1.3
[结构] eye ratio 2.6:1 ::1.2
[造型] eyeliner on lash line only, no wing ::1.2
[质感] visible pores ::1.1
[神态] eyes into camera ::1.2
```

配套负向词：

```
plastic skin, airbrushed, symmetrical template face, heavy contour,
winged eyeliner, glossy lips, colored cast, watermark, text
```

---

## C 版本标签

同一轮测多个版本时，每个版本的提示词末尾加一句，在图内右下角打标签：

```
Small text label "V-M2" in the bottom right corner.
```

标签要求：

- 短横线大写编号，与提示词一一对应（`V2-A`、`V-M2`、`V-BT-1`）。
- 只写标签，不写标题、不写说明。
- 位置固定在右下角，便于逐张对应。

---

## 骨架占位符速查

| 占位符 | 取值来源 | 常见区间 |
|---|---|---|
| 脸型纵横比 | 正脸目测 + 略强 | 1.25–1.45 |
| 颧宽/下颌宽比 | 正脸目测 | 1.05–1.25 |
| 眼裂宽高比 | 眼睛平视时目测 | 2.2–2.8 |
| 眼距（眼宽倍数） | 内眦间距 / 眼宽 | 0.9–1.2 |
| 上睑压盖虹膜比例 | 上睑到虹膜上缘 | 10%–30% |
| 唇厚比（上/下） | 正面直读 | 0.6–0.9 |
