#!/usr/bin/env python3
"""shot manifest 交付前机检。退出码 0 = 通过（可含警告），1 = 有必须修改项。

用法:
    python3 lint_manifest.py <manifest.json>
"""

import json
import re
import sys

LEGAL_FOV = {8, 12, 18, 29, 47, 63, 84, 107, 180}
LEGAL_UNIT = {"ECU", "CU", "MCU", "MS", "WS", "EWS"}
LEGAL_RATIO = {"21:9", "16:9", "4:3", "1:1", "3:4", "9:16"}
MODEL_RANGES = {
    "seedance_2.0_fast": (4, 15),
    "seedance_2.0_mini": (4, 15),
    "seedance_2.0": (4, 15),
    "seedance_2.5": (4, 30),
    "seedance_2.5_flash": (4, 30),
}
BLOCK_KEYS = {
    "scene_context", "active_references", "location_map", "first_frame",
    "format_mode", "optics", "camera", "action", "performance", "physics",
    "lighting", "color_grade", "wardrobe", "audio", "style", "output_settings",
    "positive_locks",
}
REQUIRED_BLOCKS = {"scene_context", "action", "lighting", "positive_locks"}

# 允许出现的正向锁定句（含否定词但属规范原文）
CANONICAL_PHRASES = [
    "the camera does not cut on its own",
    "the camera does not cut",
    "cuts only at the specified points",
]

MOOD_WORDS = [
    "epic", "cinematic", "cinematic look", "tense", "moody", "emotional",
    "beautiful", "stunning", "masterpiece", "dramatic atmosphere", "atmospheric vibe",
]
GEAR_NAMES = [
    "arri", "alexa", "panavision", "zeiss", "cooke", "kodak", "portra",
    "vision3", "venice", "bmpcc", "imax", "red komodo", "nolan", "villeneuve",
    "kubrick", "tarantino", "wong kar-wai", "hoyte", "spielberg", "fincher", "deakins",
]
CONTINUITY_DEPS = [
    "as above", "same as above", "as before", "as in the previous",
    "continues from the previous", "同上", "如前", "接上一条", "参照上一镜",
]
NEGATION = re.compile(r"\b(not|no|never|without|avoid|avoiding|nothing|none)\b|n't|不要|不能|不许|没有|禁止")
MM_PATTERN = re.compile(r"\d+\s?mm\b")
CJK = re.compile(r"[\u4e00-\u9fff]")


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def err(self, where, msg):
        self.errors.append(f"[{where}] {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"[{where}] {msg}")

    def emit(self):
        for e in self.errors:
            print(f"✗ {e}")
        for w in self.warnings:
            print(f"! {w}")
        print()
        print(f"错误 {len(self.errors)} 项，警告 {len(self.warnings)} 项")
        if self.errors:
            print("结果：不通过（回改后重跑）")
        else:
            print("结果：通过")


def norm(text):
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def lint_text(rep, where, text):
    if not text:
        return
    t = norm(text)
    for phrase in CANONICAL_PHRASES:
        t = t.replace(phrase, "")
    m = NEGATION.search(t)
    if m:
        rep.err(where, f"出现否定表述「{m.group(0)}」，改为正向目标状态")
    for w in MOOD_WORDS:
        if re.search(rf"\b{re.escape(w)}\b", t):
            rep.err(where, f"出现情绪/风格标签词「{w}」，改写为可见描述")
    for g in GEAR_NAMES:
        if re.search(rf"\b{re.escape(g)}\b", t):
            rep.err(where, f"出现器材/导演名「{g}」，翻译成可见特征")
    if MM_PATTERN.search(t):
        rep.err(where, "出现毫米焦距写法，改为离散视场角度数")
    for d in CONTINUITY_DEPS:
        if d in t:
            rep.err(where, f"出现跨镜依赖表述「{d}」，每条提示词必须自带完整上下文")
    if CJK.search(text):
        rep.warn(where, "正文含中文，确认仅出现在台词原文中")


def estimate_seconds(line):
    cjk = len(CJK.findall(line))
    latin_words = len(re.findall(r"[A-Za-z]+", line))
    if cjk:
        return cjk / 4.2
    return latin_words / 2.3


def main():
    if len(sys.argv) < 2:
        print("用法: python3 lint_manifest.py <manifest.json>")
        return 2
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        try:
            m = json.load(f)
        except json.JSONDecodeError as e:
            print(f"✗ manifest 不是合法 JSON：{e}")
            return 1

    rep = Report()
    project = m.get("project", {})
    model = project.get("model", "seedance_2.0_fast")
    total = project.get("total_duration", 0)
    ratio = project.get("aspect_ratio")

    if not isinstance(total, (int, float)) or total <= 0:
        rep.err("project", "total_duration 缺失或非正数")
        total = 0
    if ratio and ratio not in LEGAL_RATIO:
        rep.err("project", f"画幅 {ratio} 不在合法值 {sorted(LEGAL_RATIO)}")

    bible = m.get("bible", {})
    chars = bible.get("characters", [])
    tag_map = {}
    for c in chars:
        tag = c.get("tag")
        if not tag:
            rep.err("bible", f"角色 {c.get('id')} 缺 tag")
            continue
        tag_map[tag] = c
        anchor = c.get("anchor", "")
        if len(anchor.split()) > 60:
            rep.err("bible", f"角色 {c.get('id')} 锚点超过 60 词（{len(anchor.split())}）")

    segments = m.get("segments", [])
    shots = m.get("shots", [])
    if not segments:
        rep.err("structure", "没有 segments")
    if not shots:
        rep.err("structure", "没有 shots")

    seg_ids = [s.get("id") for s in segments]
    if len(seg_ids) != len(set(seg_ids)):
        rep.err("structure", "segment id 重复")

    shot_ids = [s.get("id") for s in shots]
    if len(shot_ids) != len(set(shot_ids)):
        rep.err("structure", "shot id 重复")

    beat_ids = {b.get("id") for b in m.get("beats", [])}

    # ---- 段级检查 ----
    total_seg = 0.0
    for seg in segments:
        sid = seg.get("id", "?")
        dur = seg.get("duration", 0)
        seg_model = seg.get("model", model)
        if not isinstance(dur, (int, float)) or dur <= 0:
            rep.err(sid, "段时长缺失或非正数")
            continue
        total_seg += dur
        lo, hi = MODEL_RANGES.get(seg_model, (4, 15))
        if seg_model not in MODEL_RANGES:
            rep.err(sid, f"未知模型 {seg_model}")
        elif not (lo <= dur <= hi):
            rep.err(sid, f"段时长 {dur:g}s 超出 {seg_model} 的 {lo}–{hi}s 区间，重排切点")

        prompt = seg.get("prompt", {})
        unknown = set(prompt.keys()) - BLOCK_KEYS
        if unknown:
            rep.err(sid, f"非法块键 {sorted(unknown)}")
        missing = REQUIRED_BLOCKS - set(k for k, v in prompt.items() if (v or "").strip())
        if missing:
            rep.err(sid, f"缺少必需块 {sorted(missing)}")
        for key, text in prompt.items():
            if key in BLOCK_KEYS and (text or "").strip():
                lint_text(rep, f"{sid}.{key}", text)

        locks = prompt.get("positive_locks", "")
        if locks and "ends on" not in norm(locks):
            rep.warn(sid, "positive_locks 未写尾态（ends on: …），下一段无法接续")

        # 标签越界
        seg_chars = {c for s in shots if s.get("segment") == sid for c in (s.get("chars") or [])}
        for tag, ch in tag_map.items():
            in_refs = tag.lower() in norm(prompt.get("active_references", ""))
            if in_refs and ch.get("id") not in seg_chars:
                rep.err(sid, f"参考标签 {tag} 出现在本段但 {ch.get('id')} 本段无镜头，标签越界")
            if ch.get("id") in seg_chars and not in_refs:
                rep.err(sid, f"{ch.get('id')} 本段有镜头，但 active_references 里没有其标签 {tag}")
        # 锚点逐字复用
        refs = norm(prompt.get("active_references", ""))
        for ch in chars:
            if ch.get("id") in seg_chars:
                anchor = norm(ch.get("anchor", ""))
                if anchor and anchor not in refs:
                    rep.err(sid, f"{ch.get('id')} 的锚点未逐字出现在 active_references")

    if total and abs(total_seg - total) > 0.5:
        rep.err("timeline", f"段时长合计 {total_seg:g}s ≠ 总时长 {total:g}s")

    # ---- 镜级检查 ----
    ordered = []
    for seg in segments:
        sid = seg.get("id")
        seg_shots = [s for s in shots if s.get("segment") == sid]
        if not seg_shots:
            rep.err(sid, "该段没有任何镜头")
            continue
        seg_shots.sort(key=lambda s: s.get("start", 0))
        cursor = 0.0
        shot_total = 0.0
        for s in seg_shots:
            ordered.append(s)
            name = s.get("id", "?")
            start = s.get("start", 0)
            dur = s.get("duration", 0)
            if abs(start - cursor) > 0.01:
                rep.err(name, f"段内时间不连续：应为 {cursor:g}s，实际 {start:g}s")
            if not isinstance(dur, (int, float)) or dur < 0.5:
                rep.err(name, "镜时长小于 0.5s 或缺失")
                dur = 0
            cursor = start + dur
            shot_total += dur

            unit = s.get("unit")
            if unit not in LEGAL_UNIT:
                rep.err(name, f"景别 {unit} 不合法")
            fov = s.get("fov")
            if fov not in LEGAL_FOV:
                rep.err(name, f"视场角 {fov} 不在离散档 {sorted(LEGAL_FOV)}")
            for field in ("camera", "content", "light", "continuity"):
                if not (s.get(field) or "").strip():
                    rep.err(name, f"字段 {field} 为空")
            if not (s.get("sound") or "").strip():
                rep.warn(name, "sound 为空（静默请显式写「静默」）")

            tags = s.get("tags") or []
            for t in tags:
                if t not in tag_map:
                    rep.err(name, f"标签 {t} 不在 bible，标签越界")
            for cid in s.get("chars") or []:
                if cid not in {c.get("id") for c in chars}:
                    rep.err(name, f"角色 {cid} 不在 bible")

            line = (s.get("dialogue") or "").strip()
            if line:
                need = estimate_seconds(line)
                if need > dur * 1.1:
                    rep.err(name, f"台词约需 {need:.1f}s，镜时长仅 {dur:g}s，拆镜或压台词")

            beat = s.get("beat")
            if beat and beat_ids and beat not in beat_ids:
                rep.err(name, f"节拍 {beat} 不在 beats 表")

        if abs(shot_total - seg.get("duration", 0)) > 0.01:
            rep.err(sid, f"镜时长合计 {shot_total:g}s ≠ 段时长 {seg.get('duration', 0):g}s")

    # 连续三镜同景别
    run_unit, run_len = None, 0
    for s in ordered:
        unit = s.get("unit")
        if unit == run_unit:
            run_len += 1
            if run_len >= 3:
                rep.err(s.get("id", "?"), f"连续 {run_len} 镜同为 {unit}，换景别")
        else:
            run_unit, run_len = unit, 1

    # 节拍落地
    used = {s.get("beat") for s in shots}
    for bid in beat_ids:
        if bid not in used:
            rep.warn("beats", f"节拍 {bid} 没有落成任何镜头")

    rep.emit()
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
