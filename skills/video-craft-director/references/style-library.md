# 风格库

四套常用签名。每套分三层：**内部依据**（只给你自己判断用，绝不写进提示词正文）、**落地文字**（可直接摘进提示词的英文片段）、**翻车点**。

选一套，取用其中与本场戏相关的三分之四，留下不需要的。

---

## 一、冷调低照度写实

**适用**：剧情片、短剧、严肃题材、夜戏、室内人像。

**内部依据**：5600K 日光做底，实景可用光为主；大画幅浅景深，高光缓慢过渡；低饱和、青绿阴影对暖肤色高光。

**落地文字**：
```
soft directional window light as the only source, exposure held at the edge of underexposure,
highlights rolling off slowly with no clipping, shadows reading cool teal-green,
warm skin values sitting isolated against the cool field,
fine grain visible in the shadows, no visible sharpening,
light source always identifiable inside the frame, haze at 20% depth between camera and subject,
skin at pore level with natural capillary flush and living catch-lights in the eyes
```

**翻车点**：把"低照度"写成"很暗"，会得到一张糊掉的死黑画面。必须同时给出**光源在哪**和**曝光落在哪里**。
浅景深写过头会让人脸一半失焦——正脸镜头禁用极浅焦点。

---

## 二、柔光低饱和

**适用**：日常向、生活感、美妆与食品、情绪向短视频、怀旧质感。

**内部依据**：老式数码感，柔焦、低饱和、轻微偏黄绿；对比度压平，高光有柔散。

**落地文字**：
```
large diffused softbox above and slightly forward, no hard shadow anywhere on the face,
contrast kept low, saturation pulled back to a muted warm-neutral palette,
highlights blooming softly at the edges, a faint halation around bright practicals,
slight green-yellow cast in the midtones, gentle vignette at the frame corners,
textures reading soft rather than razor-sharp, skin tone even with visible natural texture
```

**翻车点**：柔 ≠ 模糊。柔光仍要有清晰的眼睛和焦点。
低饱和容易滑向"发灰没颜色"，至少保留一个颜色锚点（衣料、道具或光斑）作为画面支点。

---

## 三、侘寂静物

**适用**：产品特写、茶与器物、手作、开场定场、品牌调性片。

**内部依据**：单一侧向自然光、大面积负空间、材质优先、低饱和、克制构图。

**落地文字**：
```
single raking daylight from one side at a low angle, long soft shadow falling across the surface,
large negative space, subject placed off-center on a third, nothing else in frame,
material read through texture: grain of the wood, matte of the clay, fiber of the cloth,
dust particles drifting in the light beam at 30% density,
color held to two muted values plus the natural tone of the material,
quiet and still, movement limited to a single slow gesture
```

**翻车点**：负空间不是空画面。必须有一个明确的材质主体，否则模型会随手填满画面。
"安静的"不能直译成 "quiet calm peaceful"——要写成静止状态和单次慢动作。

---

## 四、高反差硬光

**适用**：广告主视觉、动作、产品质感强打、高冲击开场。

**内部依据**：硬质小光源、深阴影、高对比、边缘光勾轮廓；变形宽银幕横向光学特征。

**落地文字**：
```
single hard source from a high side angle, deep unlit shadow occupying half the frame,
a crisp specular edge running along the contour of the subject,
strong falloff from the lit side to the shadow side,
horizontal anamorphic flare streaking across the frame from a practical in shot,
edges of frame slightly soft with mild lateral chromatic separation,
color split: cool ambient fill against warm hard key, materials reading glossy and wet
```

**翻车点**：硬光 + 深阴影最容易吃掉五官，正脸镜头必须保留最低限度的补光，否则脸会糊成一块。
变形宽银幕的横向拖影要绑到画面内的实光源上，凭空加会变成廉价滤镜光。

---

## 通用叠加项（任何一套都可以加）

| 需求 | 写法 |
|---|---|
| 去渲染感 | `photoreal capture, physically plausible light transport, no CG smoothing on surfaces` |
| 颗粒 | `fine organic grain, uneven across the frame, heavier in the shadows` |
| 大气介质 | `haze at 20% / 40% / 60% depth, building across shots` |
| 皮肤微真实 | `pore-level detail, subtle capillary flush at the cheeks and nose, eyes wet with moving catch-lights` |
| 光学眩光 | `flare only where a light source is actually in frame, its shape following the aperture` |
| 画幅质感 | `wide-format shallow depth of field, focus plane falling off naturally in front of and behind the subject` |

**所有"去 AI 味"的诉求，落点永远是：光有来源、材质有微纹理、皮肤有生理细节、镜头有光学缺陷。** 写"not AI-looking"本身毫无作用。
