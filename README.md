# my-prompts

个人私有仓库：存放自用的提示词、Skill、Agent 定义。默认 **Private**，仅本人可见。

## 目录结构

```
my-prompts/
├── README.md          # 本索引
├── prompts/           # 单独收集的提示词（按主题分文件）
├── skills/            # 完整 Skill 目录（SKILL.md + references/scripts/assets）
└── agents/            # Agent 定义（说明 / 配置）
```

## Skills 索引

> 来源：本机 `.doubao/agent_mode/workspace/.user_skills`，2026-12-26 首次入库，共 14 个。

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
| [`skill-creator`](skills/skill-creator) | 创建、改进和评估 Skill 的通用工具链（含评测脚本） | 18 |
| [`story-to-video-prompt`](skills/story-to-video-prompt) | 剧情文本转视频提示词管线：戏剧节拍 → 时长预算分镜 → 逐条提示词 | 11 |
| [`universal-scriptroom`](skills/universal-scriptroom) | 影视剧本讨论、正文写作、小说改编、台词修改与分镜分段 | 8 |
| [`video-craft-director`](skills/video-craft-director) | 电影级视频创作全流程导演系统：创意拆解、分镜表、跨镜头一致性协议 | 4 |
| [`zichantu-zhizuo`](skills/zichantu-zhizuo) | 短剧写实资产图工作台：场景大全景、四视角角色卡、双视图道具板、时尚肖像 | 11 |

## 使用方式

- **恢复 / 迁移到新机器**：把 `skills/<名称>/` 整个文件夹复制到
  `C:\Users\<用户名>\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\` 即可。
- **新增 Skill**：放进 `skills/<名称>/`，补一行本 README 索引，commit。
- **更新 Skill**：直接改 `skills/<名称>/` 下文件后 commit，历史版本可回退。

## 注意

- 不存放：模型权重、视频、大体积二进制、含密钥或客户资料的文件（单文件 ≤ 100 MB，仓库建议 < 1 GB）。
- 上传前先自查是否含 token / API key / 个人路径信息。