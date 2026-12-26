# my-prompts

A curated collection of prompts, agent **Skills** and agent definitions — shared openly.
个人提示词、Skill 与 Agent 定义的公开收藏库。

> 中文说明在前，English follows.

## 这是什么

- 给豆包办公 / Claude 等支持 Skill 的 Agent 用的技能包合集
- 聚焦三件事：**写实人像反推提示词**、**小说/剧本写作**、**AI 视频与短剧分镜**
- 持续更新，欢迎 fork、提 Issue、提 PR

## 目录结构

```
my-prompts/
├── README.md          # 本索引
├── LICENSE            # 代码脚本：MIT
├── LICENSE-DOCS.md    # 文档与提示词：CC BY 4.0
├── prompts/           # 单独收集的提示词（按主题分文件）
├── skills/            # 完整 Skill 目录（SKILL.md + references/scripts/assets）
├── agents/            # Agent 定义（说明 / 配置）
├── articles/          # AI 技术类文章摘要卡片（一篇一个文件，见 articles/README.md）
├── links/             # 资源链接登记表（按分类，如 inspiration / ai-tools）
├── docs/              # 教程、案例与资料笔记（Markdown 摘要，按主题分目录）
└── assets/            # 提示词效果图等小型图片（按 slug 目录编号存放）
```

## 怎么用

### 方式一：复制到本机技能目录（最简单）

每个 `skills/<名称>/` 就是一个完整的 Skill，整个文件夹复制到 Agent 的技能目录即可：

- 豆包办公：`C:\Users\<用户名>\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\`
- 其它支持 SKILL.md 的 Agent：放入其 skills 目录

### 方式二：克隆仓库

```bash
git clone https://github.com/SamfyRen/my-prompts.git
```

按需把里面的 skill 目录复制/软链到对应技能目录；更新时 `git pull` 即可。

### 提示词

`prompts/` 下的文件可直接当纯文本复制进对话使用；`skills/` 下每个 `SKILL.md` 的正文也是可独立参考的提示词写法。

## Skills 索引

| Skill | 用途 | 文件数 |
|---|---|---|
| [`chinese-novelist`](skills/chinese-novelist) | 中文长篇小说创作、分章写作、续写与校验，支持悬疑/言情/奇幻/科幻/历史等题材 | 35 |
| [`doubao-portrait-param-prompt`](skills/doubao-portrait-param-prompt) | 从人像照片反推可独立生图的文字提示词：神韵、辨识度与摄影氛围，含评分表与盲评协议（当前主力版本 2.4.x） | 8 |
| [`doubao-shortdrama-casting-lock`](skills/doubao-shortdrama-casting-lock) | 短剧角色锁定图/选角图：5 张 2700×4800 竖版四视角真人角色参考图 | 1 |
| [`novel-studio`](skills/novel-studio) | 长篇连载小说工业化工作台：立项、人物系统、章节生产、三层质量校验、连续性台账、合稿导出 | 67 |
| [`portrait-param-prompt`](skills/portrait-param-prompt) | 面部结构与造型参数提取、人物生图提示词、预注册评分表与迭代方法（早期版本） | 7 |
| [`portrait-to-prompt`](skills/portrait-to-prompt) | 单张照片反推分区式人物外貌提示词，跨场景保持长相，排除服饰与摄影环境 | 3 |
| [`portrait-to-prompt-v24`](skills/portrait-to-prompt-v24) | V2.4 实验版：本地轮廓与比例测量辅助的外貌反推提示词 | 7 |
| [`script-to-video-prompts-4-4`](skills/script-to-video-prompts-4-4) | 剧本转可独立生成的视频镜头提示词，含打斗库、特效库与逐镜检查 | 11 |
| [`seedance-clean`](skills/seedance-clean) | Seedance 2.0 提示词写作规范 | 1 |
| [`skill-creator`](skills/skill-creator) | 创建、改进和评估 Skill 的通用工具链（含评测脚本，第三方 Apache-2.0） | 18 |
| [`story-to-video-prompt`](skills/story-to-video-prompt) | 剧情文本转视频提示词管线：戏剧节拍 → 时长预算分镜 → 逐条提示词 | 11 |
| [`universal-scriptroom`](skills/universal-scriptroom) | 影视剧本讨论、正文写作、小说改编、台词修改与分镜分段 | 8 |
| [`video-craft-director`](skills/video-craft-director) | 电影级视频创作全流程导演系统：创意拆解、分镜表、跨镜头一致性协议 | 4 |
| [`zichantu-zhizuo`](skills/zichantu-zhizuo) | 短剧写实资产图工作台：场景大全景、四视角角色卡、双视图道具板、时尚肖像 | 11 |

## Agents 索引

| Agent | 用途 | 平台 / 模型 | 来源 |
|---|---|---|---|
| — | 暂无收录，收录后自动追加 | — | — |

## 文章索引

| 文章 | 主题 | 来源 |
|---|---|---|
| — | 暂无收录，收录后自动追加 | — |

## 许可 / License

- **提示词、文档（Markdown）**：CC BY 4.0，转载注明来源即可 — 详见 [LICENSE-DOCS.md](LICENSE-DOCS.md)
- **代码脚本**：MIT — 详见 [LICENSE](LICENSE)
- 第三方 Skill（`skill-creator`、`chinese-novelist` 等）保留各自原许可证，详见目录内文件

## 贡献 / Contributing

- 发现问题或有改进建议：直接开 Issue
- 想分享你的版本：fork 后提 PR
- 新增 Skill 请放到 `skills/<名称>/` 并补一行本 README 索引

---

## English

`my-prompts` is an open collection of prompts, Agent Skills and agent definitions,
focused on **realistic portrait prompt reverse-engineering**, **novel/screenplay writing**
and **AI video / short-drama storyboarding**.

### Usage

Copy any `skills/<name>/` folder into your Agent's skills directory (for Doubao Work on
Windows: `%LOCALAPPDATA%\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\`),
or clone the repo and symlink the skills you need. Text in `prompts/` and every `SKILL.md`
can also be used directly as standalone prompt material.

### Limits

No secrets, no model weights, no large binaries. Repo stays small and text-only
(≤ 100 MB per file, ideally < 1 GB total).

### License

- Prompts & Markdown docs: CC BY 4.0 — attribution: `SamfyRen/my-prompts`
- Code scripts: MIT
- Third-party skills keep their original licenses

Contributions welcome via issues and pull requests.