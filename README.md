# my-prompts

个人收藏的提示词（Prompt）、Agent Skill、Agent 定义与 AI 技术文章 —— 公开分享。
A curated collection of prompts, Agent Skills, agents and AI tech notes — shared openly.

## 目录

- [Prompt 索引](#prompt-索引)
- [Skills 索引](#skills-索引)
- [Agents 索引](#agents-索引)
- [文章索引](#文章索引)
- [目录结构](#目录结构)
- [怎么用](#怎么用)
- [许可](#许可--license)
- [English](#english)

## 这是什么

- 单独收集的**提示词卡片**：原文、测试平台、效果图、来源声明、免责声明，一份一个文件夹
- 给豆包办公 / Claude 等支持 Skill 的 Agent 用的**技能包合集**
- AI **技术文章摘要卡片**、Agent 定义、资源链接登记表

## Prompt 索引

> 每个 Prompt 一个文件夹：`prompts/<slug>/<slug>.md` 是卡片正文（含提示词原文、测试平台、效果图、来源声明、免责声明），配图放在同目录 `image/`。

| Prompt | 用途 | 模型 / 平台 | 效果图 |
|---|---|---|---|
| [`banana3-architecture-rendering`](prompts/banana3-architecture-rendering/banana3-architecture-rendering.md) | banana3 一键生成建筑效果图提示词：白模 / 轴测 / 图纸 → 写实建筑效果图 | banana3（Nano Banana 3）· 建筑学长 AI 无限画布 | 5 张 |
| [`satellite-site-analysis-diagram`](prompts/satellite-site-analysis-diagram/satellite-site-analysis-diagram.md) | 卫星图一键生成建筑场地分析图提示词：卫星图 → 黑白灰二维场地分析展板 | nano banana3 | 5 张 |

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

> 结构同 Prompt：`articles/<slug>/<slug>.md` 为卡片正文，配图在 `articles/<slug>/image/`。

| 文章 | 主题 | 来源 |
|---|---|---|
| — | 暂无收录，收录后自动追加 | — |

## 目录结构

```
my-prompts/
├── README.md                     # 本索引
├── LICENSE                       # 代码脚本：MIT
├── LICENSE-DOCS.md               # 文档与提示词：CC BY 4.0
├── prompts/<slug>/               # 一个 Prompt 一个文件夹
│   ├── <slug>.md                 # 提示词卡片（原文 / 测试平台 / 效果 / 来源 / 免责）
│   └── image/                    # 该提示词的效果图（01.webp、02.webp…）
├── skills/<name>/                # 完整 Skill 包（SKILL.md + references/scripts/assets）
├── articles/<slug>/              # AI 技术文章卡片（<slug>.md + image/）
├── agents/                       # Agent 定义
├── links/<category>.md           # 资源链接登记表（如 inspiration / ai-tools）
├── docs/<domain>/<slug>.md       # 其他文档、报告、笔记
└── scripts/<slug>/               # 独立代码、脚本、模板
```

## 怎么用

### 提示词

打开 `prompts/<slug>/<slug>.md`，复制「提示词内容」代码块，按「测试平台」的说明上传参考图即可；效果图看同目录 `image/`。

### Skill

每个 `skills/<名称>/` 就是一个完整的 Skill，整个文件夹复制到 Agent 的技能目录即可：

- 豆包办公：`C:\Users\<用户名>\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\`
- 其它支持 SKILL.md 的 Agent：放入其 skills 目录

或者克隆整个仓库：

```bash
git clone https://github.com/SamfyRen/my-prompts.git
```

按需把里面的 skill 目录复制 / 软链到对应技能目录；更新时 `git pull` 即可。`skills/` 下每个 `SKILL.md` 的正文也可作为独立参考的提示词写法。

## 许可 / License

- **提示词、文档（Markdown）**：CC BY 4.0，转载注明来源即可 — 详见 [LICENSE-DOCS.md](LICENSE-DOCS.md)
- **代码脚本**：MIT — 详见 [LICENSE](LICENSE)
- 第三方 Skill（`skill-creator`、`chinese-novelist` 等）保留各自原许可证，详见目录内文件
- 收录的第三方提示词与配图版权归原作者所有，各卡片内附来源声明与免责声明

## 贡献 / Contributing

- 发现问题或有改进建议：直接开 Issue
- 想分享你的版本：fork 后提 PR
- 新增 Prompt：新建 `prompts/<slug>/<slug>.md` + 同目录 `image/`，并在本 README 的 Prompt 索引表加一行
- 新增 Skill：放到 `skills/<名称>/` 并在 Skills 索引表加一行

---

## English

`my-prompts` is an open collection of prompts, Agent Skills, agent definitions and AI tech notes.

### Structure

- `prompts/<slug>/` — one folder per prompt: `<slug>.md` (prompt text, tested platform, results, source & disclaimer) + `image/` (result images)
- `skills/<name>/` — full Skill packages (copy the folder into your Agent's skills directory)
- `articles/<slug>/` — AI article summary cards (`<slug>.md` + `image/`)
- `links/` — curated link list; `agents/`, `docs/`, `scripts/` — supporting materials

### Usage

Copy `prompts/<slug>/<slug>.md`'s prompt block into your tool, or copy any `skills/<name>/` folder into your Agent's skills directory
(for Doubao Work on Windows: `%LOCALAPPDATA%\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\`),
or clone the repo and symlink what you need.

### Limits

No secrets, no model weights, no large binaries. Repo stays small and text-only
(≤ 100 MB per file, ideally < 1 GB total).

### License

- Prompts & Markdown docs: CC BY 4.0 — attribution: `SamfyRen/my-prompts`
- Code scripts: MIT
- Third-party skills and collected third-party prompts/images keep their original authors' rights

Contributions welcome via issues and pull requests.