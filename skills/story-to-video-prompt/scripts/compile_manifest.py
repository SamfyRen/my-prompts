#!/usr/bin/env python3
"""把 shot manifest 编译成可读分镜表与可直接投喂的分段提示词。

用法:
    python3 compile_manifest.py <manifest.json> --out <输出目录>
"""

import argparse
import json
import shutil
from pathlib import Path

# 分块顺序与标题，与 references/prompt-blocks.md 保持一致
BLOCK_ORDER = [
    ("scene_context", "SCENE CONTEXT"),
    ("active_references", "ACTIVE REFERENCES"),
    ("location_map", "LOCATION MAP"),
    ("first_frame", "FIRST FRAME / BLOCKING"),
    ("format_mode", "FORMAT MODE"),
    ("optics", "OPTICS"),
    ("camera", "CAMERA"),
    ("action", "ACTION"),
    ("performance", "PERFORMANCE"),
    ("physics", "PHYSICS"),
    ("lighting", "LIGHTING"),
    ("color_grade", "COLOR GRADE"),
    ("wardrobe", "WARDROBE"),
    ("audio", "AUDIO"),
    ("style", "STYLE"),
    ("output_settings", "OUTPUT SETTINGS"),
    ("positive_locks", "POSITIVE LOCKS"),
]

def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def render_prompt(segment):
    prompt = segment.get("prompt", {})
    lines = []
    for key, header in BLOCK_ORDER:
        text = (prompt.get(key) or "").strip()
        if not text:
            continue
        lines.append(header)
        lines.append(text)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def fmt_num(value):
    if isinstance(value, (int, float)):
        if abs(value - round(value)) < 1e-9:
            return f"{int(round(value))}"
        return f"{value:g}"
    return str(value)


def render_storyboard(manifest):
    project = manifest.get("project", {})
    bible = manifest.get("bible", {})
    beats = manifest.get("beats", [])
    segments = manifest.get("segments", [])
    shots = manifest.get("shots", [])

    out = []
    out.append(f"# 《{project.get('title', '未命名')}》分镜母版")
    out.append("")
    out.append("## 项目")
    out.append("")
    out.append("| 项 | 值 |")
    out.append("|---|---|")
    for label, key in [
        ("标题", "title"), ("集", "episode"), ("场", "scene"),
        ("画幅", "aspect_ratio"), ("模型", "model"),
        ("总时长", "total_duration"), ("台词语言", "language"),
    ]:
        if key in project:
            val = project[key]
            if key == "total_duration":
                val = f"{fmt_num(val)} s"
            out.append(f"| {label} | {val} |")
    out.append("")

    if beats:
        out.append("## 节拍表")
        out.append("")
        out.append("| 节拍 | 状态变化 | 观众此刻在想什么 |")
        out.append("|---|---|---|")
        for b in beats:
            out.append(f"| {b.get('id','')} | {b.get('change','')} | {b.get('note','') or '—'} |")
        out.append("")

    out.append("## 分镜表")
    out.append("")
    out.append("| # | 段 | 段内时间 | 时长 | 节拍 | 景别 | 视场角 | 机位与运动 | 画面内容 | 光线 | 声音 | 连续性锚点 |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    seg_index = {s.get("id"): i for i, s in enumerate(segments, 1)}
    ordered = []
    for s in segments:
        seg_shots = [x for x in shots if x.get("segment") == s.get("id")]
        seg_shots.sort(key=lambda x: x.get("start", 0))
        ordered.extend(seg_shots)
    for shot in ordered:
        seg_id = shot.get("segment", "")
        idx = seg_index.get(seg_id, 0)
        start = fmt_num(shot.get("start", 0))
        dur = fmt_num(shot.get("duration", 0))
        end = fmt_num(shot.get("start", 0) + shot.get("duration", 0))
        out.append(
            "| {id} | SEG{n} | {a}–{b}s | {d} | {beat} | {unit} | {fov}° | {cam} | {content} | {light} | {sound} | {cont} |".format(
                id=shot.get("id", ""), n=idx and f"{idx:02d}" or "", a=start, b=end, d=dur,
                beat=shot.get("beat", "") or "—", unit=shot.get("unit", ""),
                fov=fmt_num(shot.get("fov", "")), cam=shot.get("camera", ""),
                content=shot.get("content", ""), light=shot.get("light", ""),
                sound=shot.get("sound", "") or "静默", cont=shot.get("continuity", ""),
            )
        )
    out.append("")

    out.append("## 生成段与时间轴核对")
    out.append("")
    out.append("| 段 | 时长 | 镜数 | 镜时长合计 | 段摘要 |")
    out.append("|---|---|---|---|---|")
    total = 0.0
    for s in segments:
        seg_shots = [x for x in shots if x.get("segment") == s.get("id")]
        shot_sum = sum(x.get("duration", 0) for x in seg_shots)
        total += s.get("duration", 0)
        out.append(
            f"| {s.get('id','')} | {fmt_num(s.get('duration',0))} s | {len(seg_shots)} | "
            f"{fmt_num(shot_sum)} s | {s.get('summary','') or '—'} |"
        )
    out.append(f"| **合计** | **{fmt_num(total)} s** | {len(shots)} | "
               f"**{fmt_num(sum(x.get('duration',0) for x in shots))} s** | — |")
    out.append("")

    chars = bible.get("characters", [])
    if chars:
        out.append("## 一致性圣经快照")
        out.append("")
        if bible.get("color_temp"):
            out.append(f"- 色温：{bible.get('color_temp')}")
        for loc_id, desc in (bible.get("location") or {}).items():
            out.append(f"- 场景 {loc_id}：{desc}")
        out.append("")
        out.append("| ID | 标签 | 锚点 | 出现段 |")
        out.append("|---|---|---|---|")
        for c in chars:
            out.append(f"| {c.get('id','')} | {c.get('tag','')} | {c.get('anchor','')} | "
                       f"{'、'.join(c.get('present_in', []))} |")
        out.append("")

    return "\n".join(out).rstrip() + "\n"


def main():
    ap = argparse.ArgumentParser(description="编译 shot manifest")
    ap.add_argument("manifest")
    ap.add_argument("--out", default="out", help="输出目录")
    args = ap.parse_args()

    manifest = load(args.manifest)
    out_dir = Path(args.out)
    (out_dir / "prompts").mkdir(parents=True, exist_ok=True)

    board = render_storyboard(manifest)
    (out_dir / "storyboard.md").write_text(board, encoding="utf-8")

    for i, segment in enumerate(manifest.get("segments", []), 1):
        seg_id = segment.get("id") or f"SEG{i:02d}"
        text = render_prompt(segment)
        (out_dir / "prompts" / f"{seg_id}.txt").write_text(text, encoding="utf-8")

    shutil.copyfile(args.manifest, out_dir / "manifest.json")

    print(f"✅ storyboard.md  ({len(board.splitlines())} 行)")
    for segment in manifest.get("segments", []):
        print(f"✅ prompts/{segment.get('id','SEG')}.txt  "
              f"({fmt_num(segment.get('duration', 0))} s)")
    print(f"✅ manifest.json → {out_dir.resolve()}")


if __name__ == "__main__":
    main()
