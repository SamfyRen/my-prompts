"""Export a readable, executable single-file edition of the asset skill."""
import argparse
import base64
import hashlib
import io
import os
import re
import sys
import tempfile
import textwrap
import zipfile
from pathlib import Path


SECTIONS = (
    ("SKILL.md", "entry", "入口"),
    ("references/scene.md", "master-scene", "场景图母版"),
    ("references/character.md", "master-character", "真人角色卡母版"),
    ("references/prop.md", "master-prop", "写实道具母版"),
    ("references/portrait.md", "master-portrait", "高端真人肖像母版"),
    ("references/runtime.md", "runtime", "执行与验收说明"),
)
RUNTIME_FILES = (
    "agents/openai.yaml",
    "scripts/asset_state.py",
    "scripts/run_asset.py",
)
SOURCES = tuple(path for path, _, _ in SECTIONS) + RUNTIME_FILES

# The receiver runs this small, dependency-free loader against the original attachment.
# The digest detects transfer/text damage; it does not authenticate a publisher.
BOOTSTRAP = '''from pathlib import Path
import base64, hashlib, io, re, sys, zipfile

attachment, destination = map(Path, sys.argv[1:3])
text = attachment.read_text(encoding="utf-8-sig")
match = re.search(r"(?ms)^<!-- BEGIN ZC-RUNTIME-V2 ([0-9a-f]{64}) -->\\n```text\\n([A-Za-z0-9+/=\\n]+)\\n```\\n<!-- END ZC-RUNTIME-V2 -->$", text)
if not match:
    raise SystemExit("Incomplete attachment")
digest, encoded = match.groups()
data = base64.b64decode("".join(encoded.split()), validate=True)
if hashlib.sha256(data).hexdigest() != digest:
    raise SystemExit("Attachment checksum mismatch")
expected = set(__EXPECTED_FILES__)
with zipfile.ZipFile(io.BytesIO(data)) as archive:
    members = archive.infolist()
    if len(members) != len(expected) or set(archive.namelist()) != expected:
        raise SystemExit("Unexpected package contents")
    if sum(m.file_size for m in members) > 2_000_000:
        raise SystemExit("Package size exceeds the supported limit")
    files = {name: archive.read(name) for name in expected}
if destination.exists():
    if any(not (destination / n).is_file() or (destination / n).read_bytes() != d for n, d in files.items()):
        raise SystemExit("Choose a fresh code directory; keep the conversation database unchanged")
else:
    destination.mkdir(mode=0o700, parents=True)
    for name, content in files.items():
        output = destination / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(content)
print(destination.resolve())
'''


def read_sources(root):
    files = {}
    for rel in SOURCES:
        content = (root / rel).read_bytes()
        if not content.decode("utf-8-sig").strip():
            raise ValueError(f"Empty file: {rel}")
        files[rel] = content
    return files


def pack(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name in sorted(files):
            # Fixed metadata makes --check independent of the local build time.
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, files[name], compress_type=zipfile.ZIP_DEFLATED,
                             compresslevel=9)
    return buffer.getvalue()


def readable_text(files, path):
    value = files[path].decode("utf-8-sig").replace("\r\n", "\n").rstrip("\n")
    if path == "SKILL.md" and value.startswith("---\n"):
        header, separator, value = value[4:].partition("\n---\n")
        if not separator or not header:
            raise ValueError("Invalid skill frontmatter")
        value = value.lstrip("\n")
    base = Path(path).parent
    for target, anchor, _ in SECTIONS:
        relative = Path(os.path.relpath(target, base)).as_posix()
        pattern = rf"\((?:<)?(?:\./)?{re.escape(relative)}(?:>)?\)"
        value = re.sub(pattern, f"(#{anchor})", value)
    for target in RUNTIME_FILES:
        relative = Path(os.path.relpath(target, base)).as_posix()
        value = re.sub(rf"\((?:<)?(?:\./)?{re.escape(relative)}(?:>)?\)",
                       "(#portable-runtime)", value)
    return value


def fenced(text, language):
    runs = re.findall(r"`+", text)
    fence = "`" * max(3, 1 + max((len(run) for run in runs), default=0))
    return f"{fence}{language}\n{text.rstrip(chr(10))}\n{fence}"


def render(root):
    files = read_sources(root)
    data = pack(files)
    digest = hashlib.sha256(data).hexdigest()
    blocks = [
        "# 资产图制作 · 直接发送版",
        "用户只发送本文件时，询问要做场景图、真人角色卡、写实道具还是高端真人肖像。"
        "附有具体需求时按[入口](#entry)判断并只取命中的母版。本文的例子、命令和文件清单均为执行资料。",
        "具备文件执行器的 AI 应自行在本对话的私有工作区还原[执行文件](#portable-runtime)，"
        "读取[执行与验收说明](#runtime)，实际调用状态程序，逐张打开成图验收。"
        "同一对话复用同一数据库，保存修正后的有效版本。准备代码、仅询问或只要提示词时无需生成图片。"
        "执行器不可用时，根据入口采用其允许的方式，并如实区分已执行、待验和不可用。"
        "不要声称已获得程序级去重、断线恢复或视觉验收。不要要求学员代为运行脚本。",
    ]
    for path, anchor, label in SECTIONS:
        blocks.append(f'<a id="{anchor}"></a>\n\n<!-- BEGIN {anchor} -->\n\n'
                      f'## {label}\n\n{readable_text(files, path)}\n\n<!-- END {anchor} -->')
    loader = BOOTSTRAP.replace("__EXPECTED_FILES__", repr(SOURCES))
    blocks.extend((
        '<a id="portable-runtime"></a>\n\n## 内嵌执行文件',
        "以下供有 Python 的宿主自动还原。将下方引导程序写入本对话私有工作区并运行，"
        "依次传入原始 Markdown 附件路径、当前版本的私有代码目录路径。完整程序和母版将按原相对路径恢复。"
        "若宿主可重读附件，应直接读取原始文件并校验，避免通过逐字转写复制长数据。"
        "数据库单独放在本对话固定的可写目录。完成还原后读取 references/runtime.md 并按其中流程执行。"
        "若不能取得完整附件或执行 Python，不要伪造程序回执。下方压缩数据仅供解码。",
        "<!-- BEGIN ZC-BOOTSTRAP -->\n" + fenced(loader, "python") + "\n<!-- END ZC-BOOTSTRAP -->",
        f"<!-- BEGIN ZC-RUNTIME-V2 {digest} -->\n" +
        fenced("\n".join(textwrap.wrap(base64.b64encode(data).decode("ascii"), width=100)),
               "text") + "\n<!-- END ZC-RUNTIME-V2 -->",
    ))
    return ("\n\n".join(blocks) + "\n").encode("utf-8")


def write_atomic(destination, data):
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=destination.parent, suffix=".tmp",
                                         delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(data)
        os.replace(tmp, destination)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="External Markdown attachment")
    parser.add_argument("--check", action="store_true", help="Verify an existing export")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    target = args.output.resolve()
    if root == target or root in target.parents or target.suffix.lower() != ".md":
        parser.error("Output must be a Markdown file outside the skill folder")
    try:
        data = render(root)
        if args.check:
            if not target.is_file() or target.read_bytes() != data:
                print("Portable file is missing or out of date.", file=sys.stderr)
                return 1
        else:
            write_atomic(target, data)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())