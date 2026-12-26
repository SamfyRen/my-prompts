# Shot Manifest 规格

机读母版。它同时服务三件事：机检、重新生成、跨集复用。人写的部分（分镜表）由它编译出来，两者永远只有一份真相。

## 目录
1. 顶层结构
2. 字段约束
3. 机检项
4. 使用方式

## 1. 顶层结构

```json
{
  "project": {
    "title": "夜归",
    "episode": "E01",
    "scene": "S01",
    "aspect_ratio": "9:16",
    "model": "seedance_2.0_fast",
    "total_duration": 15.0,
    "language": "zh"
  },
  "bible": {
    "color_temp": "3200K",
    "characters": [
      { "id": "C1", "tag": "@image1", "anchor": "34-year-old woman, ...", "present_in": ["SEG01", "SEG02"] }
    ],
    "location": { "L1": "foreground door frame / midground corridor / background stairwell, light from right-rear" }
  },
  "beats": [
    { "id": "B01", "change": "从站着等到手指收紧", "note": "门外是谁？她在怕什么" }
  ],
  "beats_note": null,
  "segments": [
    {
      "id": "SEG01",
      "duration": 9.0,
      "summary": "她在门内等待，退到门后守着光缝",
      "prompt": {
        "scene_context": "…",
        "active_references": "…",
        "location_map": "…",
        "first_frame": "…",
        "format_mode": "…",
        "optics": "…",
        "camera": "…",
        "action": "…",
        "performance": "…",
        "physics": "…",
        "lighting": "…",
        "color_grade": "…",
        "wardrobe": "…",
        "audio": "…",
        "style": "…",
        "output_settings": "…",
        "positive_locks": "…"
      },
      "shots": []
    }
  ],
  "shots": [
    {
      "id": "SH01", "segment": "SEG01", "beat": "B01",
      "start": 0.0, "duration": 2.0,
      "unit": "MCU", "fov": 29,
      "camera": "eye level, 1.2m, locked off",
      "content": "她站在门内，手扶门框，目光落在走廊尽头",
      "light": "走廊顶灯从右后方来，面部半侧受光",
      "sound": "走廊低频嗡鸣",
      "continuity": "她在门内、走廊在门外、光从右后",
      "dialogue": "",
      "tags": ["@image1"],
      "chars": ["C1"]
    }
  ]
}
```

## 2. 字段约束

| 字段 | 类型 | 约束 |
|---|---|---|
| `project.total_duration` | number | >0；等于所有 segment 时长之和（±0.5） |
| `project.aspect_ratio` | string | `21:9` `16:9` `4:3` `1:1` `3:4` `9:16` |
| `project.model` | string | `seedance_2.0_fast` / `seedance_2.0_mini` / `seedance_2.0` / `seedance_2.5` |
| `bible.characters[].anchor` | string | ≤60 词；英文；跨镜逐字复用 |
| `bible.characters[].tag` | string | `@` 开头；与参考图绑定 |
| `segments[].duration` | number | 落在模型区间：fast/mini/2.0 为 4–15；2.5 为 4–30 |
| `segments[].prompt.*` | string | 只允许分块键名，未知键报错；空块会被跳过 |
| `shots[].start` | number | 段内局部时间，首镜为 0，连续无空档 |
| `shots[].duration` | number | ≥0.5；段内所有镜时长之和 = 段时长 |
| `shots[].unit` | string | ECU / CU / MCU / MS / WS / EWS |
| `shots[].fov` | number | 8 / 12 / 18 / 29 / 47 / 63 / 84 / 107 / 180 |
| `shots[].dialogue` | string | 台词原文，用于时长核对，可为空 |
| `shots[].tags` | array | 只放本镜真实入画的主体标签 |
| `shots[].chars` | array | 对应 bible 角色 id |

## 3. 机检项（`scripts/lint_manifest.py`）

错误（退出码 1，必须改）：

- 时长不闭合：段内镜时长和 ≠ 段时长；段时长和不等于总时长
- 段时长超出模型区间
- FOV 不在合法离散档
- 景别不合法；连续三镜同景别
- 提示词正文：出现否定句、器材/导演名、毫米写法、"同上/继续"类跨镜依赖
- 提示词正文：出现情绪标签词（epic / cinematic / tense / moody / emotional / beautiful）
- 块键名非法；缺 `scene_context` / `action` / `lighting` / `positive_locks`
- 标签越界：镜头里的 tag 不在 bible；或有 tag 的角色本段无镜头
- 角色锚点未逐字出现在该段 `active_references`
- 台词超时长（按 4.2 字/秒 / 2.3 词/秒估算，超出镜时长的 110% 报错）

警告（不阻断，需人工判断）：

- 节拍未落地（某 beat 没有任何镜头）
- 相邻两镜视线/屏幕方向字段缺失
- 段落结尾未写尾态（`positive_locks` 里没有 `ends on`）

## 4. 使用方式

```bash
python3 scripts/compile_manifest.py assets/example_manifest.json --out ./out
python3 scripts/lint_manifest.py ./out/manifest.json
```

`compile_manifest.py` 会把 manifest 复制到输出目录（作为交付母版），并生成 `storyboard.md` 与 `prompts/SEGxx.txt`。
