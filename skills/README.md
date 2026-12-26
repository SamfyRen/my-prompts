# skills/

给支持 `SKILL.md` 的 Agent 用的**完整 Skill 包**合集——一个 Skill 一个文件夹：`skills/<name>/`。

```
skills/
└── <name>/
    ├── SKILL.md        ← 必需：技能说明与工作流
    ├── references/     ← 可选：参考文档
    ├── scripts/        ← 可选：脚本
    └── assets/         ← 可选：技能自带素材
```

## 怎么用

把整个 `skills/<name>/` 文件夹复制到 Agent 的技能目录即可：

- 豆包办公：`C:\Users\<用户名>\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\`
- 其它支持 SKILL.md 的 Agent：放入其对应 skills 目录

也可以直接读 `SKILL.md` 当可独立参考的提示词写法。

## 约定

- 第三方 Skill **原样保留**，不改其文件，保留各自的 `LICENSE`（如 `skill-creator` 为 Apache-2.0，`chinese-novelist` 等有各自许可）。
- 新增 Skill：展开到 `skills/<name>/`（去掉多余外层包装目录，清掉 `__MACOSX`、`.DS_Store`、`Thumbs.db`），并在根 [README](../README.md#skills-索引) 的「Skills 索引」表加一行。

## 当前收录

见根 [README](../README.md#skills-索引) 的 Skills 索引表（含用途与文件数）。