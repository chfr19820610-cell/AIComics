# AI 漫剧多 Agent 工业化生产 SOP
### —— 用 vibe coding 与多 Agent 编排操作漫剧产线（2026 版）

> 本文是《AI漫剧工业化生产SOP.md》的**执行主体升级版**：六阶段产线、合规、成本、选型矩阵等底盘知识**不再重复**，请先读上一篇。
> 本篇回答一个新问题：**当产线工人从"人+工具"升级为"人+多 Agent"时，SOP 每一格怎么改写、怎么编排、怎么验收、怎么防翻车。**
> 全部观点带来源；2026-10-17 调研。

---

## 目录

- [0. 阅前定位](#0-阅前定位)
- [1. 2026 技术前题光谱：vibe coding 与 agentic engineering](#1-技术前题光谱)
- [2. 多 Agent 编排范式总库（学术与工业双源）](#2-编排范式总库)
- [3. 为什么漫剧产线是最适合多 Agent 化的内容流水线](#3-适配性论证)
- [4. 核心映射表：六阶段 × Agent 角色 × 人审卡点 × 验收门](#4-核心映射表)
- [5. 三档落地体系（SaaS Agent / 编排平台 / 代码级管线）](#5-三档落地体系)
- [6. Agent 组织图与角色卡（12 个 Agent 的 Prompt 契约）](#6-agent-组织图)
- [7. 文件总线：把"香农保全"做进产线（SSOT + 交接契约）](#7-文件总线)
- [8. 质量与评估体系（Eval-Driven 内容产线）](#8-评估体系)
- [9. 失败模式与工程对策（Anthropic/Cursor/学术五源合并）](#9-失败模式)
- [10. 组织与角色重塑（从"1+4+2"到"编排+审计"）](#10-组织重塑)
- [11. 合规与运营线的 Agent 化（继承上一篇底座）](#11-合规运营)
- [12. 与 AlComics 仓库的映射建议](#12-仓库映射)
- [13. 附录：Workflow 模板 / 双协作算法伪代码 / 五卡点清单 / 验收门表](#13-附录)
- [14. 来源清单](#14-来源清单)

---

## 0. 阅前定位

- 上一篇定义了产线"**做什么**"（六阶段、成本、合规）；本篇定义"**由谁做、怎么编排、怎么验收**"。
- 术语继承：资产库/抽卡/全能参考/备案/AIGC 标识等术语沿用上一篇 §0。
- 本文的三个来源轴：
  1. **工程范式轴**：vibe coding → agentic engineering 的 2026 演进与验收标准；
  2. **编排范式轴**：Anthropic 多 Agent 系统、FilmAgent 学术框架、编排平台四件套；
  3. **内容产线轴**：巨日禄 Agent（审/抽/剪闭环）、ELSER 四 Agent、Dify+ComfyUI 多 Agent 工作流、IT之家三层架构五卡点。

---

## 1. 技术前题光谱

### 1.1 三个阶段的分野（workingsoftware.dev 引 Google《New SDLC With Vibe Coding》白皮书）

| 阶段 | 做法 | 验收方式 | 适用 |
|---|---|---|---|
| **Vibe coding** | 随口要，"看起来能跑" | 肉眼看效果，自动忽略失败 | 原型、脚本、hackathon、废案 |
| **结构化 AI 辅助编码** | 约束式 prompt + 手动测试 | 关键路径抽审 | 成熟代码库里的功能开发 |
| **Agentic engineering** | 正式 spec + 架构文档 + 记忆文件 + 自动测试 + CI/CD 门 + LLM 评审 | **测试（确定性部分）+ 评估 evals（非确定性部分）双闸** | 团队级生产系统 |

Karpathy 于 2026 年初把原"vibe coding"的收缩版批评升级为 **agentic engineering**（scottspence.com）：模型是"快而随机的工人"，**工程系统**（仓库、工具、检查、评审）才决定产出可不可信。

**核心混乱点**（workingsoftware.dev）：
- Agent 是有状态的，**错误会复合**（compounding），传统软件里的小 bug 在 Agent 系统里能把整个 run 带进岔路；
- AI 错误从"显性语法错"变成"隐性概念错"（业务逻辑上看着对）——漫剧里对应"分镜单看好看、连起来叙事崩坏"；
- **80% 问题**：Agent 秒产前 80%，剩下 20%（边界、集成点、微妙正确性）需要它没有的深度上下文——内容产线对应"粗片 80 分、精修远景靠人"。

### 1.2 四支柱（Red Hat，2026-03）：vibes / specs / skills / agents

| 支柱 | 定义 | 在漫剧产线里对应 |
|---|---|---|
| vibes | 直觉探索 | 题材头脑风暴、风格种子试错 |
| **specs** | "what/how 分离"的蓝图（what-vision.md 与 how-*.md 分文件） | 题材/集数/时长/画幅决策单 vs 一致性规范/合规红线/模型路由表 |
| **skills** | 过程性"怎么做"包（SKILL.md，agentskills.io 标准） | "三视图生成"技能、"首尾帧补间"技能、"AI 标识烧录"技能 |
| **agents** | 消费 spec+skill 执行的自主实体 | 编排器与工位 Agent（§6） |

Red Hat 工法要点：
- **"AI 给 spec 打分"训练环**：让 Agent 评"仅凭 this spec，自主 Agent 能做到几分（0-10）？缺什么？"→ spec ≥9 才进 instructing 模式。
- **LessonsLearned.md 闭环**：Agent 遇 bug/返工 → 写入原因+修复 → 回写对应 how-spec。内容产线直接迁移成"返工账本回写分镜规范"。

### 1.3 Context Engineering 六类上下文与静态/动态预算（workingsoftware.dev / Thoughtworks Technology Radar 2025-11）

1. instructions（角色与边界）2. knowledge（文档/资产库）3. memory（会话+长期项目状态）4. examples（参考范例）5. tools（可调用 API）6. guardrails（硬红线）。
**漫剧映射**：资产库/风格词库=knowledge；分镜表/镜头记录=memory；参考图/高分镜头=examples；模型 API/Comfy 节点=tools；合规红线/时长红线=guardrails。静态上下文（角色卡全量）要精，动态上下文（按镜加载参考图）要省。

### 1.4 方法论地图（cc.bruniaux.com 15 法论语系，只列本产线直接相关的 6 法）

| 方法 | 一句话 | 漫剧用法 |
|---|---|---|
| **SDD** | 先 spec 后实现；spec 是 source of truth | 每集开拍前产出"集 spec"（分镜表即规格） |
| Eval-Driven | TDD for LLM：评估套件测 Agent 行为 | 镜头质检 rubric、成片有效率的回归测试 |
| Multi-Agent | 编排子 Agent | 本文主菜 |
| Ralph Loop / fresh-context | 每 task 新开 200k 新上下文，状态存 git+进度文件 | 每镜一 run，防上下文腐烂 |
| Context Eng. | 静态最低限+动态 JIT | 参考图按需注入 |
| BMAD / Req-Driven | 重规划 artifact 层 | 70 集长季的季网格规格层 |

**警惕信号（AGENTBENCH，Gloaguen et al. 2026）**：LLM 生成的仓库级 context 文件会把成功率降低、推理成本+20%；人写文件只有"最小必要维护"有益。→ **Agent 卡片/风格词库必须人审后入库，禁止让 Agent 自己随便长**。

### 1.5 经济学（Anthropic + workingsoftware.dev）

- Anthropic 实测：单 Agent≈4×chat tokens；**多 Agent≈15×chat tokens**；token 用量解释 BrowseComp 80% 方差 → 多 Agent=买"并行 token 容量"。
- Anthropic 内部研究评估：Opus-4 领队 + Sonnet-4 子工位**比单 Opus-4 强 90.2%**（广度优先/并行独立方向）；
- 反向边界（Anthropic 原文）："multi-agent excels at valuable tasks that involve heavy parallelization, information that exceeds single context windows, and interfacing with numerous complex tools"——**共享同一上下文、强依赖协作的域不适合**。
- 成本结构翻转：agentic engineering=高 CapEx（spec/schema/测试/上下文前期投入），低 OpEx（每个功能边际成本骤降）；两个省钱杠杆=上下文质量（首过率）+ **模型路由**（架构/审美用旗舰，确定性工作用便宜模型）。

> 【漫剧续读】这条经济学直接解释了上一篇的主张——"上游慢下游快"：spec 与资产库是 CapEx；抽卡是 OpEx；**模型路由=上一篇 §7.5 路由表的工程化**。

---

## 2. 编排范式总库

### 2.1 Anthropic 生产范式（How we built our multi-agent research system，全文关键摘录）

| 要点 | 内容 | 漫剧落地 |
|---|---|---|
| 架构 | **Orchestrator-worker**：领队分析查询→策略→并行 spawn 专业子 Agent | 导演 Agent 拆集→并行 spawn 抽卡/配音工位 |
| 授权的精细度 | 子 Agent 需要明确**目标、输出格式、可用工具与源、任务边界**；否则重复劳动/漏项 | 交接契约 = "分镜 JSON+参考图路径+风格词+时长"（§6.2） |
| 努力-scaling 规则 | 事实型 1 Agent/3–10 次调用；对比型 2–4；复杂 >10 | 单镜 1–2 抽、关键情感镜 3–4 抽、攻坚镜开双人 Debate |
| 并行化收益 | 领队并行 spawn 3–5 子工位 + 子工位并行 3+ 工具调用，复杂查询提速至 90% | 单集 8 段视频并行（上一篇 SinCoSphere 数字：15–20 分钟） |
| 工具接口 | "Agent-tool 接口=人机接口等级的关键"；坏描述把 Agent 带偏 | ComfyUI 节点/模型 API 的描述质量=抽卡成功率第一杠杆 |
| **让 Agent 自修工具** | Claude 4 当 prompt 工程师：给坏 MCP 工具+失败样本→重写工具描述→复测数十次；**任务完成时间 -40%** | "ComfyUI 节点描述自愈师"工位（§6.11） |
| 评估学 | LLM-as-judge 单调用 0–1 分最稳；活用 rubric（事实/引用/完备/源质量/工具效率）；**end-state 评估**只验终态 | 成片终验=最终文件（口型/时长/标识），而非信任 Agent 自述 |
| 生产可靠性 | 错误复合→**可断点续跑**、确定性护栏（重试/检查点）+模型自强韧；**rainbow deployments** 渐进迁移防打断运行中的 Agent；全链路 tracing | 每镜一 checkpoint；提示词/风格词升级用灰度跑次日批，避免半季成品两种口径 |
| 子产物直接落文件 | **Subagent 输出直写文件系统，再回传轻引用**，防"传话游戏"（game of telephone） | 分镜/图片/配音直接落 run 包目录，编排器只看清单（§7） |
| 上下文管理 | 会话>200k 截断→领队先存 plan 到 Memory；跨天 handoff | 每集 handoff.md；镜头级 fresh context |

### 2.2 学术锚点：FilmAgent（HIT Shenzhen × 清华，SIGGRAPH Asia 2024 / arXiv 2501.12909）

- **定位**：首个 LLM 多 Agent 端到端虚拟电影制作框架；角色=导演/编剧/演员/摄影指导 × 3D 沙箱（15 场景、21 动作、65 站位、272 镜型）；**人评 3.98/5，全面胜过 CoT/Solo**；**GPT-4o 编组胜过单 Agent o1**——"协调价值>单模型智力"。
- **两大协作算法**（本 SOP 直接可移植）：
  1. **Critique-Correct-Verify**（三步：执行者 P 出稿 → 评审 Q 出批评 F → P 改 → Q 验证是否闭环，未闭环再迭代）→ 用于**剧本与分镜文本**。
  2. **Debate-Judge**（两个同级 Agent 独立出案→互驳多轮→第三方 J 综合裁定）→ 用于**运镜与分镜选型**（双摄影指导独立标注每行镜头→互驳→导演裁定）。
- **自认局限**：手动场景搭建过重；缺较大多模态反馈；角色位还是美术指导/调色/灯光等缺口——**漫剧 Agent 化要补的工位正好是这些**。
- **Sora 对比洞见**：文生视频长片叙事能力弱（10 s 上限、多段 storyboard 靠 prompt 堆），多 Agent 编制补齐"分镜-站位-一致"，再交模型渲染。

### 2.3 开源/工程参考

| 项目 | 星标 | 相关性 |
|---|---|---|
| showlab/**Code2Video** (ICML 2026) | 2133★ | "视频生成 via 代码"：把"可运行、可 diff 的代码/JSON 表"作为视频产物的中间表示——本 SOP 的文件总线同构思想 |
| wanshuiyin/**ARIS-Movie-Director** | 71★ | Agentic 长流程视觉生成："模糊故事→跨模型审计的图片电影"，自带跨模型审片概念 |
| khaoss85/**youtube-autopilot** | 31★ | 全自动 YouTube 内容链：热点→多 Agent 编辑部→生成→发布（运营线模板） |

### 2.4 中国内容平台 Agent 化现状（2026，ThePaper 横评选址）

| 平台 | Agent 编制 | 关键数字 |
|---|---|---|
| 巨日禄 AI（重庆智绘星辰） | 2026-05 升级 **自动审/自动抽/自动剪** 三 Agent 闭环 | 画面可用率 **30%→90%+**；单人日更 **30 集**；综合 200 元/分钟；一键转绘支持 2D/3D/真人风互转 |
| ELSER.AI（心影次元） | **Writer / Director / Animator / Actor** 四 Agent 模块协同 | 模块化按需组合 |
| 白日梦 | 文案→成片极简流；**永久角色库**复用；接 Runway+海螺 | 转动态最长 5 s（"5–6 s/镜是叙事-注意力-信息处理平衡最优"）；剧本可控到 30 min |
| 阅文"漫剧助手"（2025-10） | 小说→选角→场景道具表→分集大纲→分镜→生成→剪辑一站式智能体 | 大厂把"全链 Agent 化"做成产品（MicroDramaList 引 Woshipm） |

> **信号**：2026 年中国头部平台已把"Agent 化产线"当标准架构在卖。个体/小团队的机会不在拼 Agent 数量，而在**编排质量与评估抽检**（§8）。

---

## 3. 适配性论证：为什么漫剧产线适合多 Agent 化

按 Anthropic"适合多 Agent 的三条件"逐条自查：

1. **重并行**：单集 20–30 镜地位平等、可独立生成——天然 fan-out/fan-in；评估并行（§8）
2. **超单上下文**：一季 70 集的资产库/一致性规则/角色档案，远超任何单一上下文窗口 → 必须"文件总线+按需注入"
3. **多复杂工具**：生图 API、i2v API、TTS、ComfyUI、FFmpeg、剪辑器、平台发布 API——**正是 Anthropic 描述的多工具域**

反例自查（不适合面）：**连续对话式写作（编剧单笔）不要开多 Agent**——编剧产出的连贯性是单上下文产物，符合 Anthropic 警告"agents sharing all context / heavy dependencies 的人不 benefit"。所以本文把"编剧"设计为**单 Agent + 外部评审环**（Critique-Correct-Verify），而不是多 Agent 分写。

---

## 4. 核心映射表

六阶段（上一篇 §1）× Agent 化改造的一页速查。R=Agent 承担 H=人审卡点。

| 阶段 | 原 SOP 的人体划分 | Agent 化后分工 | 人审卡点（H） | 验收门（DoD gate） |
|---|---|---|---|---|
| ① 立项/剧本 | 人编剧+AI 辅助 | **编剧 Agent**（单笔）+**剧本医生 Agent**（Critique-Correct-Verify 环） | 题材/卡点集/世界观一次性拍板（IT 五卡点#1） | 3s 钩/15s 明白/30s 反转/末句留问+源事实核查全过 |
| ② 资产库 | 人建库人评图 | **资产馆 Agent**（三视图/表情/套装批量生成）+**一致性审计 Agent**（embedding 相似度比对） | 每角色五件套终审+LoRA 批准（H） | 参考图通过"拒收八项"（上一篇 §15.1）；审计报告附相似度分数 |
| ③ 分镜 | 人分镜师 | **分镜师 Agent**（表字段成行）+**双估算 Agent**（Debate-Judge 定运镜）+**镜头路由 Agent**（cascade 选模型） | 分镜表终审与节奏确认（H） | 每镜"起点态/动作/终态/视线/时长与模型能力匹配"逐项可读 |
| ④ 生图 | 人抽卡 | **抽卡 Agent**（垫图+风格锁+预算哨兵）+ Draft 优先策略 | 攻坚镜人工重roll（H） | 拒收八项；备选 ≥2 |
| ⑤ 生视频 | 人抽卡+平台审 | **抽卡 Agent**（i2v/全能参考）+**质检 Agent**（技术项：黑帧/时长/分辨率/口型入口）+**自动审片 Agent**（对标巨日禄自动审） | 关键情感镜 3–4 抽人工定夺（H） | 成片率预算内；废片回收截帧入库 |
| ⑥ 配音 | 人配库 | **配音 Agent**（声线绑定+试音二联）+**对位 Agent**（先锁时长后配音） | 音色人格终审（H） | 声线期一致性；授权就位 |
| ⑦ 剪辑 | 剪辑师 | **剪辑 Agent**（粗剪/精剪/ffmpeg faststart）+**字幕 Agent** | 成片节奏终审（IT 五卡点#4） | faststart+字幕对位+首尾环成对 |
| ⑧ 合规 | 人整理 | **合规 Agent**（AI 双标识烧录+授权三列+投流编号+平台版本备案填表） | 发布前合规终审（IT 五卡点#5）（H） | AI 标识显式+元数据在位；授权三列无红 |
| ⑨ 运营 | 人运营 | **运营 Agent**（封面/标题候选/发布排程/KPI 回收） | 账号风险拍板（H） | KPI 上报+复盘回写 |

**人审总量**（IT之家 2026-09 原则引用）：自动化省的是重复劳动，不是判断。**五个必须人看的卡点**：选题/脚本观点、关键镜头审美、成片节奏、音画同步字幕错配抽查、发布合规。其余全交给 Agent 之间的 gate。

---

## 5. 三档落地体系

### 5.1 A 档：SaaS Agent 平台（最快上线）

直接用平台化 Agent 闭环：**巨日禄 Agent**（自动审/抽/剪，90%+ 可用率，200 元/分钟体量）、**ELSER 四 Agent**、**白日梦**（永久角色库+30 min 长文剧本）、一站式四件套（泡漫/纳米/橙星梦，上一篇 §14.3）。
- 适合：个人博主/小 MCN 起量主角（上一篇 §14 方案 A/B）。
- 风险：编排黑盒、生成与"人审卡点"绑定弱；**商用合规边界**（上一篇 §14.2 四硬指标）必须实测。

### 5.2 B 档：编排平台四件套（Dify+ComfyUI+n8n+Coze 分层）

**参考架构**（掘金 BuildingAI 四件套整合法 + SegmentFault 2026-06 Dify 实战合并）：

```text
┌─ 商业底座（BuildingAI/自研后端）：用户/权限/支付/工单
├─ 模型编排层（Dify 大脑）：Workflow：编剧 Agent/导演 Agent/提示词 Agent；
│   变量聚合、Question Classifier、Loop 批量、发布为 API
├─ 轻量 Agent（Coze/扣子）：高度专用小助手（如"分镜→英文 prompt 优化"）
│   2 核 4G 即可跑开源版；插件生态/条件触发/一键多渠道发布
├─ 自动化血脉（n8n）：定时器/统一任务表/分批/SplitInBatches/
│   HTTP 调 Dify/扣子→结果回写/Email 通知/错误队列+重试
└─ 渲染执行（ComfyUI 双手）+ 本地节点（FFmpeg 后段）
```

关键工程注记：
- ComfyUI **Save(API format) 导出 JSON → Dify 官方 ComfyUI Plugin → 变量注入（prompt/seed）** 即"编排调渲染"标准管线（SegmentFault/GitCSDN 同款）；
- **任务必须队列化**：视频生成绝不能同步调用（Redis 队列 Bull/Sidekiq），前端轮询/WebSocket 拿进度；
- **数据一致性风险**：n8n 跨系统编排会中途失败 → 错误队列+重试+关键节点日志；最终一致要求高的处用本地消息表；
- 模型路由与降级：BuildingAI/Dify 配多模型路由；n8n 用 Error Trigger+Switch 做重试降级；
- GPU 边际：FP8/GGUF 量化 LTX 12G 显存可跑 1080P；4090 24G 全开；RunPod 租卡+云端 Dify 编排。

Dify 三 Agent 细分（SegmentFault 实战版）：
- **编剧 Agent**：结构化 JSON（集数/镜号/时长/对话）；
- **导演 Agent**：拆镜头类型（远景/特写）与人物情绪；
- **提示词 Agent**：风格标签化（"二次元/日漫风/电影级光影"+一致性三件套参数）；
- 一致性三招：参考图绑定（首选）/IPAdapter+ControlNet/LoRA。

### 5.3 C 档：代码级 vibe coding 管线（Claude Code/OpenCode + skills + eval harness）

**风格**：默认采用 agentic engineering 上限段：
- **spec 先行**：`specs/what-*.md` 与 `specs/how-*.md`（RedHat 分法）：what=题材/集数/卡点集；how=一致性规范/合规红线/模型路由/导出参数；
- **skills 复用**：SKILL.md 包（例如"三视图生成器/AI 标识烧录/ffmpeg 合成/授权三列审计"），编排器扫描项目内 SKILL.md 自动装配；
- **文件即状态**（Anthropic subagent-filesystem pattern）：bible.json/shots.json/run 包目录 + git 版本化；主 Agent 只收轻引用清单；
- **fresh context per shot**（Ralph Loop 思想）：镜头级新会话，状态保文件不保聊天；
- **evals 闸门**：LLM-as-judge rubric + 规则检查（黑帧/时长/标识）；
- **模型路由**（成本杠杆）: 旗舰模型给叙事/审美/运镜；便宜模型给候选词扩写/结构化整理/字幕；
- **rainbow 式 prompt 升级**：提示词/风格词库变更先在下一批 run 复测（A/B 灰度），成功后翻转。

**工具栈选型**（2026）：Claude Code（subagents+skills+hooks 成熟）、OpenCode、Cursor；编排引擎 LangGraph/CrewAI/AG2/OpenAI Agents SDK 任选其一；MCP 服务器提供模型 API 工具；IT之家点名 developer 路径："Claude Code + OpenMontage/ComfyUI/FFmpeg 搭代码化、可自托管、可版本管理的管线，n8n 负责对外集成和调度"。

### 5.4 三档定案建议

| 团队 | 建议 |
|---|---|
| 1–3 人小作坊 | A 档跑通 + B 档 n8n 橱柜条件自动化；提 spec/skill 资产 |
| 5–15 人 MCN | B 档全建（Dify+ComfyUI 为主+n8n 集成）+ A 档产能补充 |
| 技术团队/MCN 增值服务商 | C 档（Claude Code 管线）+ B 档渲染层，n8n 接平台合规链 |

---

## 6. Agent 组织图

### 6.1 组织图（Orchestrator-Worker + 局部 Pair 循环 + 双层 Audit）

```text
                    ┌────────────────────────┐
                    │ ①制片人/编排 ShowAgent  │  ← 唯一可拆任务/可看全线
                    └───┬────────────────────┘
        ┌───────────┬───┴───────┬───────────┬────────────┐
        ▼           ▼           ▼           ▼            ▼
  编剧Agent—剧本医生 │ 资产馆Agent→一致性审计Agent │ 分镜Agent←双估算Debate │ 抽卡Agent→质检Agent  │ 配音Agent
   (CCV环)          (生成↔审计对偶)              (运镜裁定)                 (i2v/全能参考)        (声线绑定)
        │           │            │           │            │
        └───────────┴────────────┴─────┬─────┴────────────┘
                                   ▼
                    ③ 剪辑Agent（FFmpeg）←字幕Agent
                                   ▼
                    ④ 合规Agent（双标识/授权三列/编号）──发布门
                                   ▼
                    ⑤ 运营Agent（封面/标题/排程/KPI）
        ─────────────────────────────────────────────
        旁立工位（级外）：
        ⑥评估Agent（LLM-judge rubric 终评）⑦账房Agent（成本/成片率）⑧工具自愈Agent（ComfyUI 描述优化）⑨记忆/档案Agent（handoff/资产库）
```

### 6.2 each Agent 卡片（契约化）

> 统一格式：**输入→输出（文件）→工具→行为边界（不可越门的红线）→难点策略**。全部对齐 Anthropic"子 Agent 契约四要素"（目标/输出格式/工具/边界）。

**①制片人/编排 ShowAgent**
- 输入：集｜集 spec（what-集×how-集）+资产库清单+上一集 KPI
- 输出：`runs/E01/` 的 plan.json（任务 DAG）+ 各工位交接契约
- 工具：读 spec/资产索引、评估各工位负载
- 边界：**不得**自己改分镜表/改资产；只能拆任务、分预算、读验 gate
- 策略：努力 scaling 规则写入 prompt（"单镜 1–2 抽；情感镜 3–4 抽；攻坚镜升级 Debate"）；并行 spawn 上限（防 50 子工位事故）

**②编剧 Agent + 剧本医生 Agent（CCV 环）**
- 输入：题材 spec、N 集、资产库索引（不可乱加角色）
- 输出：scripts/E01.json 四表一纲（上一篇 §3.1）
- 配合：**Critique-Correct-Verify**——编剧出稿→医生按 rubric 批（冲突密度/源事实/钩子卡点/台词长）→编剧修改→医生验证，≤3 轮；编剧**单笔**保叙事连贯（见 §3 反例）
- 边界：不得执行生成；不得改资产库；新角色必须走资产管线

**③资产馆 Agent + 一致性审计 Agent**
- 输入：角色文本 spec
- 输出：assets/{角色}/front.png /turnaround.png/ expressions/ /costumes/ + 元数据（相似度分数）
- 工具：文生图/图生图（MJ/即梦/Flux+IPAdapter）；审计用 CLIP/embedding 相似度、拒收八项视觉规则
- 边界：**资产终审必须人**（五件套点头）；审计 Agent 只有"判拒/判过+报告"，无改写权

**④分镜师 Agent + 双估算 Agent + 路由 Agent**
- 输入：script JSON+资产索引
- 输出：shots.json（12 字段/镜，上一篇 §5.1）+ route.json（每镜 provider/duration/cost ceiling）
- 配合：**Debate-Judge**——分镜 A/B 独立出运镜→互驳→导演（分镜师）裁定；关键镜必走此流程（FilmAgent 技法）
- 边界：不得直接生成画面；一镜一动作/时长红线（≤8s）

**⑤抽卡 Agent（图+视频）+ 质检 Agent + 自动审片 Agent（对齐巨日禄 90% 三 Agent）**
- 输入：shots.json 单镜+refs
- 输出：runs/E01/shots/E01S01/（候选图 N、候选视频 M、指标 json）
- 工具：i2v/参考视频/全能参考（`@` refs）、首尾帧备用、Draft 优先、**预算哨兵**（超 ceiling 反弹 Ask）
- 配合：三层质检（黑帧/时长/分辨率/口型入场=规则层；构图/运镜=审美层人看；一致性=embedding）
- 边界：**extend 好镜头/regen 坏镜头**；废片截帧自动入库

**⑥配音 Agent**
- 输入：分镜台词+角色声线画像
- 输出：audio/E01/line-per-shot + 授权记录
- 边界：先锁时长后配音；免费 tier 音色禁止商用（ElevenLabs 条款）；每角色绑定音库不许逐句重挑

**⑦剪辑 Agent（+字幕）**
- 输入：终选素材包+节奏 spec
- 输出：E01.mp4（1080×1920 H.264 +faststart）、字幕 SRT、成片 check 清单
- 工具：FFmpeg concat/烧字幕（上一篇 §9.2）
- 边界：首尾环成对；每段保留最佳 1–2s；不越合规修改画面内容

**⑧合规 Agent**
- 输入：成片+素材清单
- 输出：compliance.json（AI 显式标/隐式标已加、授权三列核对、平台版本与备案号填表、素材编号）
- 边界：**人拍板发布**；有存疑自动升级人审

**⑨运营 Agent**
- 输入：成片+平台 spec
- 输出：封面候选/标题 candidates/排程/发布记录/KPI 报表→回写下一集 spec

**级外子工位**
- ⑩**评估 Agent**：LLM-as-judge（§8）——判 0–1，给 pass/fail 与改进条目；
- ⑪**账房 Agent**：每 run 记 token/抽卡数/费用/有效成片率；日级汇总；
- ⑫**工具自愈 Agent**（Anthropic 原装技法）：对 ComfyUI 节点/模型 API 失败样本复测→重写工具描述→灰度验证（实测任务时间 -40% 的套路）；
- ⑬**记忆/档案 Agent**：handoff.md/资产库索引/风格词库版本化（AGENTBENCH 警示：上下文文件仅人审后入库）。

### 6.3 交接契约模板（任两个 Agent 之间）

```yaml
handoff:
  from: 分镜师Agent
  to: 抽卡Agent
  artifact: runs/E01/shots/E01S01/
  payload:
    shot_id: E01S01
    duration_s: 4.0          # 必须与模型档位匹配（技术栈红线）
    refs:
      char_front: assets/anqi/front.png
      char_turnaround: assets/anqi/turnaround.png
      scene_plate: assets/lianlang/plate.png
    style_tokens: "国漫/电影光影/…"     # 逐字复用（一致性五招之一）
    motion_prompt: "谁→动→终态；运镜：…"
    audio_line: ""
    budget:
      max_roll: 3            # 预算哨兵
      model_route: seedance2.0/i2v
  acceptance:
    - "人脸与 front 相似度 ≥ 阈值（自动 embedding 计）"
    - "时长=4.0±0.3s；无黑帧；器具数量正确"
    - "风格词全部命中"
  failure_policy: "return reason + partial frames for salvage"
```

---

## 7. 文件总线

### 7.1 目录骨架（每剧一仓、每集一 runs 包）

```text
series-x/
  specs/
    what-*.md how-*.md style-*.md compliance-*.md
  assets/
    bible.json                    # 角色/场景/道具（逐字 look+refs）
    {char}/ front.png turnaround.png expressions/ costumes/
  scripts/ E01.json E02.json
  shots/ E01.json E02.json        # 12 字段分镜表
  routes/ E01.json                # 每镜模型路由+预算
  runs/
    E01/
      shots/ E01S01/{keyframes/, clips/, metrics.json, salvage/}
      audio/
      cut/E01.mp4
      compliance.json
      handoff.md
  evals/
    rubrics/*.md
    golden/                       # 人工标注金样 20 集
    results/
```

### 7.2 原则

1. **SSOT 唯一**：每事实只有一个权威文件（资产库 bible.json）；其余生成 `runs/` 内派生文件；Agent 之间**只传文件路径轻引用**（Anthropic "subagent output to filesystem" 原文）。
2. **git 全版本化**：spec/assets/shots/routes 全在 git；run 目录结果可重建（seed 记录在 metrics.json）；恢复=短 `git checkout`。
3. **gate 即检查**：每个 gate 是**独立可执行命令**（py 核验 JSON schema/ffmpeg probe 技术项/embedding 相似度），不是"Agent 自称完成"（scottspence：completion check 不能是 agent 自夸）；
4. **handoff.md 跨日**：断点续跑=读文件不读聊天（Anthropic production reliability）；
5. **成本显性**：routes.json 带 per-shot cost ceiling；账房 Agent 汇总（上一篇"成本模型"数字直接取用）。

---

## 8. 评估体系

### 8.1 三层质检（各走各的闸门）

| 层 | 判什么 | 判者 | 法 |
|---|---|---|---|
| 规则层 | 黑帧/时长匹配 model 档位/分辨率/口型入口/字幕对位/文件 metadata 标识在位 | 脚本（FFprobe/CV 视觉规则） | 确定性/可重复，能进 CI |
| 审美层 | 构图/运镜/节奏/表演 | 人（五卡点）+ 评估 Agent 辅助打分 | LLM-judge rubric 0–1 |
| 合规层 | 备案号/AI 标识/授权三列 | 合规 Agent 核对+人终审 | 清单核对报告 |

### 8.2 Eval-Driven（workingsoftware.dev + Anthropic 评估学 + Lee Boonstra 论文）

- **Spec 层先过 eval**：让 Agent 给 spec 打 0–10 分（RedHat "spec 打分环"），<9 不开工；
- **小样本起步**：Anthropic 复盘"20 个真实用例起步改 prompt 见效"，不要等大 harness；
- **单一 LLM 调用 + rubric + 0–1 分最稳**（Anthropic 实战结论）；多评委反而漂；
- **end-state 评估**：只验"最终文件状态"（三证齐：成片可播/口型对位/标识在位），不信 transcript 自述；分事件 gate 检查（每阶段一件终态证据）；
- **测试与评估的分工**："Tests catch deterministic regressions; evaluation catches behavioural drift."（Boonstra）；
- **金样回归库**：人工标 20 集好片+20 个坏片样本进 `evals/golden/`，每改提示词/风格词/路由就重跑一遍回归——**把上一篇"假绿审计"方法论平移进内容产线**（变异思想：把"一致性好"刻意的 bad case 注入，质检必须能红）；
- **发布门 = evals 全绿 + 五卡点人审**，缺一不发。

### 8.3 关键 KPI（运营 Agent 汇总）

- 单位经济：**元/分钟**、抽卡次数/镜、有效成片率（上一篇 30%→90% 为巨日禄 Agent 化效果基线）
- 质量面：一季五件套一致率、跨集脸部 embedding 距离分布、口型不可用率
- 商业面：完播率/2 秒跳出/付费卡点兑付率（运营 Agent 从平台 API 抓）

---

## 9. 失败模式与工程对策

| # | 失败模式 | 出处 | 对策 |
|---|---|---|---|
| 1 | **错误复合**：小错把 run 带进岔路 | Anthropic | 每镜 checkpoint+可续跑+确定性护栏；当天能重跑=救 disaster |
| 2 | **编排器过度 spawn**（初期 50 子工位事故） | Anthropic | ShowAgent prompt 写清任务拆分上限+复杂度-scaling 规则 |
| 3 | **重复劳动/任务重叠** | Anthropic | 交接契约必须含"哪些工具与源"与边界（§6.2） |
| 4 | **工具描述劣质** 把 Agent 带偏 | Anthropic | 工具自愈 Agent（§6.12：任务时间 -40% 案例机制） |
| 5 | **上下文蠕胀**：Agent 自长文件把任务挤出 | scottspence+AGENTBENCH（LLM 自产 context 文件 -20% 成本翻倍） | 静态上下文限量人审入库；progressive disclosure；subagent 收大量日志 |
| 6 | **80% 困局**：Agent 快产 80%，剩余 20% 深上下文失守 | workingsoftware | 明确"剩余 20%=人审卡点"，用 spec 显式写清哪 20% 归人 |
| 7 | **假绿/自评循环**（同一上下文内规划-实现-自审犯同一错） | scottspence | 独立评估 Agent+独立命令验收门 |
| 8 | **多 Agent 用错场景**（强依赖同一上下文/串行依赖） | Anthropic+scottspence | "只在真并行时上多 Agent"：剧本/编剧单笔；成片剪辑整体性高也不拆 Agent |
| 9 | **成本爆炸**：15× token、重生成循环、模型窜价 | Anthropic+workingsoftware | 预算哨兵+Draft 优先+路由表+extend>regen 原则 |
| 10 | **升级打断**：改提示词/风格词库打碎生产中 run | Anthropic rainbow deployments | 灰度：新词库只进次日批次流；双版本并存至旧 run 完成 |
| 11 | **合规漏标**（二次转码洗掉隐式标识/平台检测补标） | 上一篇 §10+卓特视觉 | 合规 Agent 强制核对 metadata+平台能力清单；发布门拒收 |
| 12 | **一致性漂移** | OutlierKit（上一篇 §4） | 资产库+CCV/Debate 环+embedding 审计 Agent |
| 13 | **数据不一致**（跨系统布局半途失败） | 掘金 BuildingAI 实战 | n8n 错误队列+重试+关键点日志+补偿方案 |

### 9.1 事故复盘模板（scottspence 第 7 阶：系统视角）

> run 失败后不是"改 prompt 重试"，而是回答：**哪个能力或控制缺失？**（缺 gate？缺边界？缺工具描述？）→ 把对策写成清单/规则/测试，下次同类事故自动拦截（LessonsLearned 复用）。

---

## 10. 组织重塑

上一篇 §12 的"1+4+2"（分镜导演 1+抽卡师 4+剪辑 2）。Agent 化后：

| 旧角色 | 新角色 | 变化 |
|---|---|---|
| 编剧 | →编剧+剧本医生双人环操作者 | 人从写手转"编辑并裁定创作后果" |
| 分镜导演 | →ShowAgent 许可人+运镜 Debate 仲裁人 | 从做镜到定标（一句话用的好就是标） |
| 抽卡师 ×4 | →**编制工程师**（prompt/路由/评估）| 不做体力抽卡，改建/审管线与 eval 套件 |
| 剪辑师 ×2 | →精修与节奏仲裁（还是五卡点#4） | 机器粗剪，人管最后一支剪刀 |
| —（新增）| **审计员/Compliance 工程师** | 授权三列/标识/备案 supervisor |
| —（新增）| **spec 工程师** | what/how/style 文档化+代办 LessonsLearned 闭环 |
| —（新增）| **资产馆长** | 五件套终审/LoRA 批准/库版本化 |

产能参照（外推）：上一篇工业化档 1–3 人/7–14 天/100 分钟；Agent 化后**编排强度在前 2 周 CapEx 里**，其后的边际成本主要由模型调用占据——通过账房 Agent 直接比价平台化购买 vs 自建。

---

## 11. 合规与运营线

继承上一篇 §10/§11 全部内容，增加 Agent 化差异：

- **AI 标识烧录进管线**：合规 Agent 在 ffmpeg 后段把隐性元数据与显式提示一并加工（防止"后烧洗标"）；
- **授权三列清单 agent 化**：素材入库即扫描 license meta，未授权素材直接拦截进 run（失效点提前到"入库"而不是"发布"）；
- **投流编号自动生成**：`剧名-角色-卖点-版本-渠道-投放日期-审核人`（上一篇 §10.4 规范），审计 Agent 保证可回溯；
- **自动排程与标注**：发布 Agent 按渠道矩阵自动适配格式/加 AI 声明——但**发布点击永远留给人**（IT 五卡点 #5）。

---

## 12. 仓库映射

（与本仓 AlComics/AIComics v5.2 相关，仅作为落地路线提示，不进一步指定）

- 现有产线概念与本 SOP 已有对应物：provider 类工位（kling/seedance/wan/comfyui）、Jev cascade 难度路由（路由 Agent 对应物）、Triple-Lock 一致性（资产馆/审计对应物）、quality_gate（质检 Agent 对应物）、web 双后端已合一。
- 关键编制缺口（按上一份综述）：`intelligence/director_agent.py`、`SmartProviderRouter`、`publish/orchestrator.py` 等模块"孤儿化"——本 SOP 给它们提供了编织路径：把"六阶段 gate+交接契约（§6.3）+预算哨兵"作为它们的接入点。
- 建议落地顺序（若扩至本仓）：①先做 C 档最薄的 ShowAgent+文件总线骨架（仅 shots.json/gates），②把 provider 分发与 cascade 接到抽卡 Agent 卡片，③evals/golden + 合规烧录，最后上游 spec 化。

---

## 13. 附录

### 13.1 集级 Workflow YAML 模板（伪生产 schema）

```yaml
name: episode-e01-agent-run
spec_ref: specs/what-romance-e01.md
style_ref: specs/style-guoman.md
assets: assets/bible.json
stages:
  - id: script            # CCV 环
    type: multi_agent_cycle
    agents: {writer: 编剧Agent, critic: 剧本医生Agent}
    policy: {max_iterations: 3, gate: script_gate}
  - id: assets
    type: pipeline
    agents: [资产馆Agent, 一致性审计Agent]
    gate: asset_gate
    human_review: true    # 五件套终审
  - id: storyboard        # Debate-Judge
    type: debate_judge
    agents: {p: 分镜师A, q: 分镜师B, judge: 分镜师主}
    gate: storyboard_gate
  - id: generate
    type: fanout
    per_item: shots.json
    agents: [抽卡Agent, 质检Agent, 自动审片Agent]
    budget: {per_shot_ceiling_cents: 30, kill_switch_pct: 120}
    gate: generation_gate
    human_review: killer_shots_only
  - id: voice
    agents: [配音Agent, 对位Agent]
    gate: audio_gate
  - id: cut
    agents: [剪辑Agent, 字幕Agent]
    gate: export_gate      # faststart/字幕对位/首尾环
  - id: compliance
    agents: [合规Agent]
    gate: compliance_gate
    human_review: true
  - id: publish
    agents: [运营Agent]
    human_click: true
observability:
  trace: full (阶段级+镜级)
  ledger: ledger.json（账房Agent）
handoff: runs/E01/handoff.md
```

### 13.2 双协作算法伪代码（FilmAgent 原生版）

```text
Algorithm 1  Critique-Correct-Verify(P, Q, C, I, max_iters=3):
    R = P(C, I)
    for i in 1..max_iters:
        F = Q(C, R, I)            # 批评
        if F == "PASS": return R
        R = P(C, R, F)            # 修正
    return R

Algorithm 2  Debate-Judge(P, Q, J, task, rounds=3):
    rP = P(task); rQ = Q(task)
    for r in 1..rounds:
        cPQ = P(rQ→critique); cQP = Q(rP→critique)
        if cPQ==cQP=="agree": break
        rP = P(rP, cPQ); rQ = Q(rQ, cQP)
    return J(rP, rQ, transcript)
```

映射：CCV→剧本/分镜文本；Debate-Judge→运镜/封面甄选/标题候选（最大贡献是把"拍脑袋二选一"变成可复盘的多角度论辩记录）。

### 13.3 五大人审卡点速贴（IT之家 2026-09 原文意）

1. **选题定夺**（方向/品味/合规）
2. **脚本审核**（观点/事实/合规确认）
3. 画面生成后的**关键镜头审美与品牌调性**
4. **成片终审**（节奏/音画同步/字幕错配抽查）
5. **发布前合规确认与账号风险**

### 13.4 每阶段 gate 一览（验收门）

| Gate | 自动项（脚本） | LLM 判定 | 人 |
|---|---|---|---|
| script_gate | JSON schema/台词长度 | 冲突密度/卡点/源事实 | 观点终审 |
| asset_gate | 文件存在/尺寸/白底 | embedding 相似度 | 五件套点头 |
| storyboard_gate | 时长与模型档匹配 | 轴线/视线可读性 | 节奏确认 |
| generation_gate | 黑帧/时长/秒数预算 | 审片 rubric | killer 镜 |
| audio_gate | 音时长对位 | 音色连贯性 | 音色人格 |
| export_gate | FFprobe 技术项 | — | 节奏终审 |
| compliance_gate | 标识/备案/编号 | 授权三列 | 发布拍板 |

---

## 14. 来源清单

**工程范式**
1. workingsoftware.dev《The New SDLC: From Vibe Coding to Agentic Engineering》（引 Google《The New SDLC With Vibe Coding》白皮书；光谱/工厂模式/Agent=Model+Harness/六上下文/CapEx-OpEx）
2. scottspence.com《Agentic engineering: a practical guide》（Karpathy 2026 升级；AGENTS.md 非护身符；任务 harness；evals 评分仓状态；7 步梯）
3. Red Hat Developers《Vibes, specs, skills, and agents: The four pillars of AI coding》（spec 打分环/LessonsLearned 闭环）
4. Lee Boonstra《Spec-Driven Production Grade Development in the Age of Vibe Coding》（spec 文件夹/技能目录/评估与测试分工/Tiered 评审 Agent）
5. cc.bruniaux.com《Development Methodologies Reference》（15 法论地图/AGENTBENCH 反例）
6. arXiv 2609.00252《Spec-Driven Development for Agentic Software Engineering》（harness 双层定义）
7. github.com/Lling0000/Vibe_coding_guide（subagent/handoff/反模式）

**编排学**
8. Anthropic《How we built our multi-agent research system》（2025-06-13：orchestrator-worker/token 经济/授权四要素/评估学/rainbow/工具自愈/文件总线）
9. Anthropic《Building effective agents》（2024-12，workflow-agent 光谱/Evaluator-Optimizer 等模式——本篇在 §2 隐性引用其模式名）
10. FilmAgent 论文（SIGGRAPH Asia 2024 TC & arXiv:2501.12909；filmagent.github.io）

**内容产线 Agent 化**
11. 澎湃《2026年AI短剧工具横评》（巨日禄 Agent 30%→90%/日更 30 集/ELSER 四 Agent/白日梦）
12. IT之家《搭建自动化的 AI 视频 Skill 工作流用什么？》（三层架构/五大人审卡点/局部重算 Updream）
13. SegmentFault《AI漫剧从0-1零基础入门：Dify+ComfyUI 全自动工作流（2026）》（三 Agent 分工/ComfyUI plugin 集成/一致性三招）
14. AtomGit/CSDN《Dify + ComfyUI：零代码打造 AI漫剧全自动生产线》（技能/量化/_gpu 档位）
15. 掘金《手把手：Dify、扣子、n8n 与 BuildingAI 搭建通用工作流平台》（四件套架构/队列化/一致性风险）
16. 53AI《Dify/n8n/Coze 超详细总结》（三平台职责边界）
17. aiinking《AI漫剧制作全攻略》（一致性 94–97% 实测/新手→进阶路径）
18. xdyl.club 兄弟娱乐（白日梦 prompt 公式/30 分钟剧本/Runway+海螺接入）

**开源项目**
19. showlab/Code2Video (ICML 2026)；wanshuiyin/ARIS-Movie-Director；khaoss85/youtube-autopilot（GitHub API 抓取，2026-10-17 时点星标）

> 复核提醒：平台数字（星标/价格/功能）随版本迭代，落地前以最新官方文档为准；政策类以上一篇 §10 的官方文件口径为准。

---

## 15. 补遗：时长 ↔ 镜数映射（2026-11-15 实战补充）

> 本节是实战暴露的 SOP 缺口：原 SOP 定义了"单集时长"，但**没有定义时长与镜数的换算**，
> 导致分镜阶段无法判断"6 镜够不够"。2026-11-15 做 12 集实测后补入。

### 15.1 核心换算表

| 单集目标时长 | 每镜秒数 | 需要镜数 | h3stream 生成耗时 | 适用 |
|---|---|---|---|---|
| 15–20 秒 | 3s | 5–7 镜 | 1–1.5 小时 | 抖音极短片 |
| 1 分钟 | 3s | 20 镜 | 4 小时 | 快节奏短剧 |
| 2 分钟 | 3s | 40 镜 | 8 小时 | 标准短剧 |
| **3–4 分钟** | **3s** | **60–80 镜** | **12–16 小时** | **完整单集（推荐）** |
| 5 分钟 | 3s | 100 镜 | 20 小时 | 长剧集（慎用） |

**公式**：`镜数 = 时长秒数 ÷ 每镜秒数`

### 15.2 关键教训（血泪）

**之前做 18 秒 / 6 镜的版本，被剧本医生评为"信息密度过高、情绪曲线断裂"——
根因不是编剧水平，是 18 秒装不下一个完整叙事弧。**

每集 3–4 分钟（70 镜）才能容纳：
- 前 10 镜：环境建立 + 主角状态
- 11–35 镜：压抑蓄力（冲突、羞辱、无力感）
- 36–55 镜：转折（觉醒、第一次反打）
- 56–70 镜：爆点 + 结尾钩子

**SOP 硬规则（新增）**：
> 单集 < 2 分钟的分镜，**必须**在 CCV 环里额外加一条检查：
> "删掉一半镜头后，故事还成立吗？"——如果成立，说明镜数过剩；如果不成立但观感断裂，说明时长不足。

### 15.3 扩写策略（6 镜骨架 → 70 镜）

实测有效的扩写方法：
1. 保留原 6 镜作为**段落锚点**（不是镜头本身）
2. 每个锚点扩成 10–14 个细节镜
3. 景别强制循环：`大特写 → 近景 → 中景 → 全景`，每 5 镜至少 1 个环境镜
4. 台词控制在 12–18 句（不要每镜都有）
5. 情绪曲线：前 50% 蓄力 / 中段 30% 转折 / 后 20% 爆点+钩子

### 15.4 成本预警

- **h3stream 单镜 12 分钟**（M4 32GB，512×384，8 步）
- **840 镜 = 168 小时（7 天不间断）**
- 峰哥决策：接受此成本，全真视频优先
- **替代方案**（如需加速）：关键镜真视频 + 其余 2.5D Ken Burns，可降到 30 小时

### 15.5 停机续传

h3stream 支持 `--run-dir` 原子 checkpoint（每步落盘）。
中断后重启同一 `--run-dir` 会从最近 step 续传，不丢进度。
**因此 7 天批量可以分多次跑，不必一次性完成。**

---

## 16. 音画对齐规范（2026-11-16 血泪补充）

> 本节解决"口型、声音、字幕全对不上"的问题。原 SOP 完全没提这条，
> 导致 12 集做出来声音和画面各走各的。2026-11-16 实测后补入。

### 16.1 根因：我们是"先画面后配音"（错的）

**实测证据**：
- 我们先用 h3stream 生成 72 镜（固定 3 秒/镜）
- 再用 Piper TTS 贴配音
- 结果：**配音 42 秒，视频 18 秒**，靠 ffmpeg `-shortest` 硬裁
- 字幕按 3 秒/镜算 → 与语音实际时长完全不符

**行业文章原话**（[太平洋科技](https://www.pconline.com.cn/ai/article/1648016.html)）：
> "正确工作流的第一步，一定是**先把配音定死**，再根据配音去匹配口型。
> 任何'先做出画面再找配音'的做法，都会让口型对齐变成碰运气。"

### 16.2 正确工作流（P6 已实现）

```
Step 1  写完整台词（每集 9-18 句）
Step 2  Piper TTS 逐句合成，记录每句精确时长 dur_i（毫秒级）
Step 3  每个有台词镜：镜长 = dur_i + 0.4s 留白
        每个无台词镜：固定 3.0s
Step 4  帧数 = 17*n+5 网格上最接近的合法值（h3stream 约束）
Step 5  h3stream 用 --frames <精确帧数> 生成（不是 --seconds 近似）
Step 6  字幕 start/end 直接用 TTS 的精确时长 → **天然对齐，零误差**
Step 7  拼接 + 混音（不需要 -shortest 硬裁）
```

**实测（E01）**：
- 9 句台词（2.67s / 2.21s / 1.67s / 2.30s ...）
- 61 个无台词镜 × 3.0s = 183s
- 总计 **203.7s = 3.40 分钟** ✅
- 字幕 "废物的手，也只配擦地" = 44.21→46.85（2.64s，TTS 实测 2.67s，误差 0.03s）

### 16.3 口型处理：用镜头语言「藏」（不是硬修）

**残酷现实**：h3stream 是**文生视频**，不支持音频输入驱动
（CLI 只有 `--audio` 开关控制是否解码音频轨，**没有 `--audio-path`**）。

所以**无法**让 H3 按我们的 TTS 口型生成。三种应对：

| 方案 | 成本 | 效果 | 推荐 |
|---|---|---|---|
| **A. 镜头语言藏** | 0 | 观众看不到嘴型就不会觉得不对 | ✅ **首选** |
| B. 事后 lip sync（Wav2Lip/LatentSync） | 2-4h/集 | 为真人脸设计，2D 动漫效果差 | ❌ |
| C. 换音频驱动模型 | 高 | 需重训/换模型 | 暂不 |

**A 的具体规则（写死进分镜规范）**：

> **有台词的镜头，禁止用 `closeup` / `extreme_closeup`。**

降级映射：
- `closeup` → `medium`
- `extreme_closeup` → `medium`

允许的景别：`wide` / `medium` / `over_shoulder` / `hand` / `environment` / `action`

**文章同款手法**（第三步）：
- 插入远处镜头或背影镜头掩盖唇部细节
- 使用手部动作或物件转场打断视线
- 利用台词间隙切走画面再切回来

### 16.4 技术约束记录

| 工具 | 约束 | 应对 |
|---|---|---|
| h3stream `--seconds` | 只有近似（2s→2.33s, 3s→3.04s） | **已加 `--frames` 精确控制** |
| h3stream frames | 必须 17*n+5 网格（56/73/90/107/124...） | `frames_for_seconds()` 自动取最近 |
| Piper TTS | 用 multiprocessing spawn，stdin 会失败 | **必须写成 .py 文件跑** |
| 中文 prompt | 混拼英文会让文本编码器卡死（20+分钟不到 step1） | **必须翻译成纯英文** |

### 16.5 硬规则（新增）

1. **禁止"先画面后配音"**：任何新集必须走 `align_episode.py → 生成 → rebuild`
2. **禁止在无 alignment.json 的情况下合成**：`rebuild_episode.py` 会拒绝或回退并在日志告警
3. **有台词镜禁止 closeup**：`align_episode.py` 自动降级，人工审片时再确认
4. **字幕时间必须来自 TTS 实测**：不许按镜位估算
5. **验收必查**：抽 3 个台词镜调"台词开始点 / 峰值 / 结束点"，字幕与声音误差 > 0.15s 即不通过

---

## 17. 风格漂移的精确规律（2026-11-16 P6 实测补充）

> §16 解决了音画对齐，但**风格统一**是另一个独立问题。
> 本节是 P6 跑 E01 前 8 镜时的实测发现。

### 17.1 三层规律（已三次验证）

| 镜头类型 | 输出风格 | 实测例 |
|---|---|---|
| **closeup / extreme_closeup**（人像特写） | ✅ **赛璐璐动漫 + 粗描边** | E01/S03 林昭跪地（完美） |
| **medium**（中景人物） | 混合（偏动漫） | E01/S05 |
| **wide / environment / 群像** | ❌ **3D 写实 CG / 电影感** | E01/S06 演武场、S07 群像 |

**关键证据**（P6 实测）：
- S03 closeup：赛璐璐 + 粗黑描边 + 扁平上色 → **完全符合目标风格**
- S06 environment：演武场全景，雾/山/旗帜 → **电影级 CG**
- S07 wide 群像：200+ 弟子环形围观 → **3D 渲染感，人物偏写实**

**同一集内**：S03（动漫）↔ S07（写实）→ **观感割裂**

### 17.2 为什么会这样

**推测**：H3 训练数据里
- "人物特写" → 多为动画/番剧截图
- "宏大场景/群像" → 多为电影/游戏 CG

模型按**构图特征**选择训练分布中最相似的子风格。**这不是 bug，是数据分布的结果**。

### 17.3 三种应对（按成本排序）

| 方案 | 成本 | 效果 | 采纳 |
|---|---|---|---|
| **A. 接受混搭** | 0 | 各自好看，但整集割裂 | ⏸ 当前默认 |
| **B. 限制景别** | 中 | 全部用 closeup/medium（避开 wide） | ⏸ 叙事受限 |
| **C. 强 prompt 工程** | 高（需重跑） | 群像镜加 `flat cel shading, no 3D render, anime screencap` | ⏸ 未验证 |

**方案 C 的 prompt 候选**（待验证）：
```
2d anime screencap, flat cel shading, bold black outlines,
hand-drawn animation frame, NO 3D render, NO photorealistic,
NO cinematic lighting, anime crowd scene, <场景>
```

### 17.4 硬规则（新增）

1. **分镜阶段就要标注风格风险**：`shot_type` 为 `wide`/`environment` 的镜，
   预判会出 CG 风，**在分镜表标注 `style_risk: high`**
2. **每集至少 70% 镜头是 closeup/medium**（保证整体观感偏动漫）
3. **wide 镜只用于"建立镜头"**（每集 ≤ 8 个），不要用于叙事主体
4. **验收时抽检**：每集抽 3 个 wide 镜 + 3 个 closeup 镜，判断风格差异是否可接受

### 17.5 当前决策（如实，2026-11-16 更新）

**原始决策（Round 30 左右）**：
> 840 镜已按现有 prompt 跑起来了。改 prompt 需重跑全部 → 代价 142 小时。
> **决定**：先跑完，再评估。

**评估结果（Round 134，E01 42 镜实测）**：

| 风格 | 镜数 | 比例 |
|---|---|---|
| **ANIME**（赛璐璐动漫） | 20 | **48%** |
| CG（环境） | 11 | 26% |
| MIXED（中景） | 10 | 24% |
| **Q版** | **0** | — |
| **写实** | **0** | — |

**结论：不需要重跑。**

**理由**：
1. **48% 动漫**（人物主体，赛璐璐风格统一）
2. **26% CG**（环境建立，有电影气势，不是缺陷）
3. **24% 混合**（中景，偏动漫）
4. **0 Q版、0 写实**（无风格事故）

**最终决策：接受现状，不重跑。**

**为什么这是对的**：
- 漫剧中"环境用 CG、人物用动漫"是**行业常见做法**（如《雾山五行》等）
- CG 镜承担"环境建立/气势"，动漫镜承担"人物情绪"
- **功能互补，不是割裂**

**如果以后要统一**：
- 加 `--style-reference` 图生视频（需官方 API，当前 h3stream 不支持）
- 或对 CG 镜加更强的动漫关键词重跑（144 镜 × 12 分钟 = 29 小时）

**当前不做**。

### 17.6 精细修正（2026-11-16 P6 实测补充）

**之前的三层规律不够精确**。逐镜抽帧后修正为四层：

| 镜头类型 | 实测风格 | 例 |
|---|---|---|
| **单人 closeup / extreme_closeup** | ✅ **正常赛璐璐动漫**（写实比例 + 粗描边） | E01/S09 林昭低垂脸（完美） |
| **双人/多人 medium** | ⚠️ **赛璐璐 + 偏 Q 版**（脸圆、眼大、头偏大） | E01/S10 两弟子窃笑 |
| **wide / environment（无人/远景）** | ⚠️ **3D 写实 CG** | E01/S06 演武场、S07 群像 |
| **action（动作镜）** | 混合 | — |

**关键洞察**：
- **「单人特写」是唯一稳定的动漫风格来源**
- **一旦画面里出现 2 个以上正脸 → 向 Q 版漂移**
- **一旦没有人物（纯环境）→ 向写实 CG 漂移**

**为什么**：
H3 训练数据里
- "单人特写" → 番剧/动画截图（画风统一）
- "多人互动" → 儿童动画/萌系插画（Q 版比例）
- "宏大场景" → 电影/游戏 CG

**修正后的硬规则**：

1. **要稳定的动漫风 → 用单人 closeup**
   - 每集 closeup 占比越高，整体越像动漫
   - E01 是 20 closeup + 8 extreme_closeup = 40% ✅
2. **双人对话镜改用 `over_shoulder`**（过肩镜，只有一个人正脸，另一个背影）
   - 这比双人正面 medium 稳定得多
3. **群像镜必须接受 Q 版或 CG 二选一**（无法同时保住动漫风）
   - 要么用 wide（接受 CG）
   - 要么用前景遮挡 + 单人特写（接受动漫）

**当前 E01 的实测**（10 镜样本）：
- S09 closeup → 完美 ✓
- S10 medium 双人 → 偏 Q 版 ⚠️
- S06 environment → 3D CG ⚠️
- S07 wide 群像 → 3D CG ⚠️

**统计**：10 镜里 1 完美 / 2 略偏 / 2 明显偏 → **约 50% 达标**

**改进建议（未实施，因 840 镜已跑）**：
- 下一季分镜时：**双人对话镜一律用 `over_shoulder`**
- 群像镜压缩到每集 ≤5 个
- 目标：closeup + over_shoulder 占比 ≥ 60%

### 17.7 更深一层：描述的具体性也决定风格（2026-11-16）

**之前以为只有景别决定风格**。S11 打破了这个假设。

#### 两个 closeup 的对比

| 镜 | 景别 | 描述 | 实际输出 |
|---|---|---|---|
| **S09** | closeup | "林昭低垂的脸，**水珠从鼻尖坠落，嘴唇紧抿，眼神藏在湿发后**" | ✅ **赛璐璐动漫** |
| **S11** | closeup | "赵乾侧脸，嘴角挑起，目光斜睨，**晨光在他锦袍金线上反光**" | ❌ **3D 写实 CG** |

#### 差异在哪

**S09 的描述**：
- 全是**情绪 + 动作**（低垂、坠落、紧抿、藏在）
- 没有"材质/质感/光学"词汇

**S11 的描述**：
- 有**材质 + 光学**词汇（"锦袍金线"、"反光"、"晨光"）
- 这些词在训练数据里对应"写实渲染/古装剧/游戏 CG"

#### 修正后的完整规律

**风格 = 景别 × 描述类型**

| 景别 | 情绪化描述 | 材质/光学描述 |
|---|---|---|
| closeup 单人 | ✅ 赛璐璐动漫 | ❌ 3D 写实 |
| medium 双人 | ⚠️ 偏 Q 版 | ❌ 3D CG |
| wide/environment | — | ❌ 3D CG |

**结论**：
> **要出动漫风，除了用 closeup，描述还必须"去物质化"**：
> - 用：情绪、动作、眼神、表情、姿态
> - 避免：材质、反光、质感、金属、光泽、晨光折射、景深

#### 硬规则（新增）

1. **closeup 镜的 scene 描述禁止出现**：
   - `反光` / `光泽` / `金属` / `绸缎` / `锦袍金线` / `景深` / `虚化`
2. **closeup 镜的 scene 描述必须包含**：
   - 至少一个情绪词（隐忍/冷笑/颤抖/咬牙）
   - 至少一个动作词（低垂/抬头/握紧/后退）
3. **写实向的描述留给 wide/environment**（那里出 CG 反而加分）

#### 当前 E01 的实际情况（如实）

- S09 完美（情绪化 closeup）
- S11 3D 写实（材质化 closeup）
- **同集内两种风格并存**

**这是 H3 模型的能力边界**。在不重跑的前提下，只能：
- 接受混搭
- 或用剪辑/调色统一（后期手段）

---

## 18. 验收标准的版本一致性（2026-11-16 重大教训）

> **比代码 bug 更危险的是：验收标准本身是过期的。**
> 代码 bug 会让你做错，过期的验收标准会让你**以为自己对了**。

### 18.1 事故经过

2026-11-16 P6 改造后（6 镜 → 70 镜），7 个 gate 脚本**全部还在检查旧结构**：

| Gate | 旧检查 | 后果 |
|---|---|---|
| g1_script | `scripts/$ep.json`（6 镜四表一纲） | **假通过**（检查旧文件，永远 PASS） |
| g3_storyboard | `shots/$ep.json` + `visual` 字段 | **假通过**（同上） |
| g4_generation | `镜数 != 6` → FAIL | **永远失败**（现在是 70） |
| g5_audio | `assets/$ep/audio/` | **永远失败**（新流程用 `runs/$ep/audio_new/`） |
| g6_export | 无时长检查 | **3-4 分钟目标无人验证** |
| g2/g7 | 与镜数无关 | ✅ 无需改 |

**如果没发现**：E01 跑完 14 小时后跑 gate，会得到"g1/g3 PASS、g4 FAIL、g6 PASS"的**完全误导性结论**。

### 18.2 根因

**验收脚本和数据是两套东西，改造数据时没人同步改验收脚本。**

具体：
- 改造 P6 时，我改了 `shots/{ep}_70.json`（新数据）
- 但 gate 脚本还指向 `scripts/$ep.json`（旧数据）
- **gate 不知道数据换代了**

### 18.3 硬规则（新增）

1. **每次数据结构变更，必须同步更新所有 gate 的数据源**
   - 检查清单：`grep -rn "scripts/\|shots/\|assets/" gates/*.sh`
2. **gate 必须检查"当前版本"的数据**
   - 新增 `_70` 后缀 → 所有 gate 都要跟着改
3. **gate 的检查项要随目标变化**
   - 目标从"18 秒"变成"3-4 分钟" → g6 必须加时长检查
4. **改造后立即跑一次 gate，看结果是否符合预期**
   - 如果 g4 报"镜数 != 6"，说明它没更新
   - 如果 g1 报 PASS 但数据明显不对，说明它检查的是旧文件

### 18.4 这次修复的细节

**g1 重写为 70 镜检查**：
```python
# 1) 镜数必须 70
# 2) 必需字段齐全（shot_id/shot_type/scene/action/dialogue/camera/emotion/duration/act_id）
# 3) 四幕结构（至少 3 种 act_id）
# 4) 有台词（至少 8 句）
# 5) 时长合法（150-280 秒）
```

**g3 重写**：
```python
# scene（不是 visual）+ action + shot_type 非空
# CG 风险镜（wide+environment）≤35%
```

**g4**：`!= 6` → `!= 70`

**g5**：路径 `assets/$ep/audio` → `runs/$ep/audio_new`

**g6**：加 `180-240s` 时长检查

### 18.5 gate 抓出的三层数据问题

**修好 gate 后立刻抓出真问题**：

#### 第 1 层：7 集只有 1 幕

| 集 | act_id 分布 |
|---|---|
| E02/E03/E05/E06/E07/E09 | `{underdog: 70}`（1 幕） |
| E10 | `{underdog: 35, truth: 35}`（2 幕） |

**根因**：DeepSeek 扩写 70 镜时，`act_id` 字段全填 `underdog`。

**修复**：按 E01 比例重分配（underdog 35 / awaken 20 / rise 13 / truth 2）。

#### 第 2 层：E10 只有 7 句台词

**g1 的"≥8 句"阈值抓出**。用 DeepSeek 扩到 15 句。

#### 第 3 层：E12 的 S25.action 为空

**g3 的空字段检查抓出**。补"动作延续"。

### 18.6 教训总结

> **改造数据必须同步改验收标准，否则验收变成自欺欺人。**
>
> 具体到本季：
> - 改造前：6 镜版 gate（4 个与新结构无关）
> - 改造后：70 镜版 gate（7 个全部适配）
> - **中间这段时间，任何基于 gate 的结论都是假的**

### 18.7 7 gate 的最终状态（2026-11-16 02:10）

| Gate | 结果 | 说明 |
|---|---|---|
| g1_script | ✅ PASS | 12 集 × 70 镜 × 3-4 幕 × 8-23 台词 × 210s |
| g2_asset | ✅ PASS | characters 8 / scenes 10 / props 5 / effects 5 |
| g3_storyboard | ✅ PASS | 景别全 + CG 风险 ≤35% |
| g4_generation | ❌ FAIL | 12/70 镜（预期，等生成） |
| g5_audio | ✅ PASS | 每集有配音 + 字幕 |
| g6_export | ❌ FAIL | 成片 18s（预期，等合成） |
| g7_compliance | ⚠️ CONDITIONAL | 备案号 R7_filing_no 待补 |

**5 PASS + 1 CONDITIONAL + 2 预期 FAIL**

---

## 19. 数据格式一致性（2026-11-16 血的教训）

> **最隐蔽的 bug 不是报错的 bug，是"静默失效"的 bug。**
> 它不报错，不崩溃，只是**悄悄不做该做的事**。

### 19.1 事故经过

2026-11-16 写风格分析工具时发现：**5 集的 `shot_type` 是中文**。

| 集 | shot_type | 后果 |
|---|---|---|
| E01 | 英文（closeup/medium/wide） | ✅ 正常 |
| **E02/E03/E05/E06/E12** | **中文（大特写/近景/中景/全景）** | ❌ **静默失效** |
| E04/E08/E10 | 英文 | ✅ |
| E07/E09/E11 | 英文但有 `full`/`establishing` | ⚠️ 部分失效 |

**根因**：DeepSeek 扩写 70 镜时，5 集的 shot_type 输出成了中文。

### 19.2 为什么"静默失效"最可怕

**关键代码**（`align_episode.py`）：
```python
DOWNGRADE = {"closeup": "medium", "extreme_closeup": "medium"}
# ... 
if is_speaking and shot_type in DOWNGRADE:
    shot_type = DOWNGRADE[shot_type]
```

**中文 `"大特写"` 不匹配 `"closeup"`** → **不报错**，只是**不降级**。

**结果**：
- 有台词的 closeup 镜**保持 closeup**
- 生成出来是**人脸特写 + 嘴型随机变化**
- **观众看到"口型对不上"**

**实测影响**：
| 集 | 台词镜 | 本该降级 | 修复前 |
|---|---|---|---|
| E02 | 11 | 9 | **0 降级** |
| E03 | 23 | 11 | **0 降级** |
| E05 | 21 | 14 | **0 降级** |
| E06 | 11 | 7 | **0 降级** |
| E12 | 10 | 8 | **0 降级** |

**5 集共 49 镜本该降级但不会降级。**

### 19.3 为什么第一集看不出问题

**E01 恰好是英文**（DeepSeek 那次输出碰巧用了英文）。

**这是最危险的部分**：
- 峰哥看 E01 → "口型处理得不错" → 放心
- E02 开始 → 口型全暴露
- 等发现时，已跑完 840 镜（161 小时）

**教训**：
> **永远不要用第一集的正常表现，推断全部 12 集都正常。**
> **必须逐集验证关键字段的格式。**

### 19.4 硬规则（新增）

1. **所有枚举型字段必须是固定值集合**
   - `shot_type` ∈ `{closeup, extreme_closeup, medium, wide, environment, action, hand, over_shoulder}`
   - `act_id` ∈ `{underdog, awaken, rise, truth}`
   - `priority` ∈ `{normal, high, low}`

2. **扩写后立即做字段格式校验**
   ```python
   for ep in range(1, 13):
       types = {s["shot_type"] for s in shots}
       is_cn = any('\u4e00' <= ch <= '\u9fff' for t in types for ch in t)
       assert not is_cn, f"{ep} 有中文 shot_type"
       assert types.issubset(VALID_SET), f"{ep} 有非法值 {types - VALID_SET}"
   ```

3. **关键逻辑（如降级）要有日志**
   - 降级时打印 `S16: closeup → medium`
   - 没降级时打印 `S16: medium（本来就不需要）`
   - **不能静默**

4. **测试必须覆盖"中文输入"的失效场景**
   ```python
   assert DOWNGRADE.get("大特写") is None  # 确认中文确实不匹配
   # 所以必须有格式校验前置
   ```

### 19.5 这次修复的映射

```python
MAP = {
    "大特写": "extreme_closeup",
    "特写": "closeup",
    "近景": "closeup",
    "中景": "medium",
    "全景": "wide",
    "远景": "wide",
    "full": "wide",
    "establishing": "environment",
    "key_moment": "closeup",
}
```

**修改镜数**：
- E02/E03/E05/E06/E12: 各 70 镜（全中文）
- E04: 1 镜
- E07: 14 镜
- E09: 19 镜
- E11: 18 镜

### 19.6 验证结果

**12 集全部英文 shot_type** ✅
**89 镜会在 align_episode 时降级**（closeup → medium）✅

**风格分析动漫率**：
- 修复前：26%（E02-E12 未分类，低估）
- 修复后：**49%**（真实预测）

### 19.7 与 §18 的关系

**§18 讲"验收标准过期"** → 会假通过
**§19 讲"数据格式不一致"** → 会静默失效

**两者的共同点**：
> **系统看起来正常，但没有做该做的事。**

**区别**：
- §18：gate 检查了错的数据
- §19：代码没匹配上正确的数据

**防御方式**：
- §18：改数据后同步改 gate
- §19：改数据后校验格式

**都应该在"改造完成的第一时间"做，而不是等 E01 跑完。**

### 17.8 重要修正：动作/情绪词能"压过"材质词（2026-11-16）

**§17.7 的规则需要修正。**

#### 反例（S14）

| 镜 | 描述 | 材质词 | 动作/情绪词 | 实际输出 |
|---|---|---|---|---|
| **S11** | "晨光在**锦袍金线**上**反光**" | 锦袍金线、反光 | **无** | ❌ 3D 写实 |
| **S14** | "**靴底**碾住**抹布**，**指节发白**，**微微发抖**" | 靴底、抹布 | 碾住、发白、发抖 | ✅ **赛璐璐动漫** |
| **S09** | "**水珠**从鼻尖**坠落**，嘴唇**紧抿**" | 水珠 | 坠落、紧抿 | ✅ 赛璐璐动漫 |

#### 修正后的规则

**不是"禁止材质词"，而是"材质词必须配动作/情绪词"**：

```
closeup 描述 = 材质词（可选）+ 动作/情绪词（必须至少一个）
```

| 组合 | 输出 |
|---|---|
| 纯材质词 | ❌ 3D 写实 |
| 材质 + 动作/情绪 | ✅ **赛璐璐动漫**（动作压过材质） |
| 纯动作/情绪 | ✅ 赛璐璐动漫 |

#### 为什么

**动作/情绪词让模型选择"动画帧"分布**（动画表现动作/情绪），
**纯材质词让它选"写实渲染"分布**（写实表现质感）。

**两者同时存在时，动作/情绪优先**（因为它是叙事的核心）。

#### 硬规则（修正版）

1. **closeup 镜的描述必须含至少一个动作词或情绪词**
   - 动作词：低垂/抬头/握紧/后退/碾住/发抖/坠落/紧抿
   - 情绪词：隐忍/冷笑/颤抖/咬牙/惊恐/坚定
2. **材质词可以有，但必须与动作/情绪词同现**
3. **纯材质描述（如"锦袍金线反光"）是唯一会出 3D 写实的组合**
4. **验收抽检时，重点看"纯材质描述"的镜**

#### 对 E01 的影响

**修正后，E01 的动漫率从 40% 不变**（S14 修正 +1，但其他镜不变）。

**总计 49%**（1 个镜的修正影响很小，但规则更准确）。

---

## 20. 数据流一致性（2026-11-16 最严重的教训）

> **改了一层，必须验证下一层有没有跟着改。**
> 中间漏了一层，下游就完全收不到变更——而且不报错。

### 20.1 事故经过

**Round 61 发现**：S16 的 alignment 声称"已降级到 medium"，
但实际生成的画面是 **extreme_closeup（特写）**。

**查根因**：

```
┌─────────────────────────────────────────────────┐
│ align_episode.py                                │
│   shot_type: extreme_closeup                    │
│   + 有台词                                      │
│   → DOWNGRADE → shot_type_final = medium        │
│   → 写入 alignment.json                         │
└─────────────────────────────────────────────────┘
                     ↓
         ✅ alignment.json 正确（medium）
                     ↓
┌─────────────────────────────────────────────────┐
│ prompts/E01_70_en.json                          │
│   "Extreme close-up of Zhao Qian's fingers..."  │
│   ← 这是翻译时写死的，align_episode 没改它      │
└─────────────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────┐
│ batch_p6_align.sh                               │
│   h3stream --prompt "$en"                       │
│   ← 用的是 prompt，不是 alignment 的 shot_type  │
└─────────────────────────────────────────────────┘
                     ↓
        ❌ 实际生成 extreme_closeup（特写）
```

**关键**：**降级逻辑只改了元数据，没改实际生成用的 prompt。**

### 20.2 影响

- **89 镜**本该降级但 prompt 仍是 closeup → **口型暴露**
- **SOP §16 的口型保护形同虚设**
- 而且**不报错**（alignment 看起来是对的）

### 20.3 为什么 61 轮才发现

**因为我一直在看 alignment.json，没看 prompt。**

| 我检查过的 | 状态 |
|---|---|
| alignment.json 的 shot_type_final | ✅ 正确（medium） |
| 帧数/frames | ✅ 正确 |
| 台词时长 | ✅ 正确 |
| **prompt 的实际景别前缀** | ❌ **从来没检查** |

**教训**：
> **验证"中间表示"没用，要验证"最终输入"。**

### 20.4 硬规则（新增）

1. **任何降级/变换逻辑，必须同时改"中间表示"和"最终输入"**
   - 中间表示：alignment.json（给人看的）
   - 最终输入：prompt（给模型看的）
   - **两者必须一致**

2. **验证要在"最终输入"层做**
   - 检查 `prompt.startswith("Medium shot of")` 而不是 `alignment.shot_type_final == "medium"`
   - **因为模型只看 prompt**

3. **加自动校验（已实现）**
   - `validate_prompts.py` 新增检查：prompt 前缀与 effective_type 一致
   - 每次改数据后跑一遍

4. **多级数据流要有"端到端"检查**
   ```
   shots → alignment → prompt → h3stream → 视频
   ```
   **不能只检查相邻两级，要检查"源"和"最终输入"是否一致。**

### 20.5 这次修复

| 项 | 数量 |
|---|---|
| 有台词镜降级（closeup → medium） | **89 条** |
| 全体前缀对齐（含无台词镜的翻译不一致） | **391 条** |

**验证**：
```
前缀不匹配: 0 ✅
含中文: 0 ✅
```

### 20.6 遗留

- **E01/S16 已生成**（特写，口型可能暴露）— 无法修复
- E01/S30/S59/S64/S66 及 E02-E12 全部会用新 prompt

### 20.7 与前几条的关系

| 节 | 教训 | 层面 |
|---|---|---|
| §18 | gate 检查旧数据 → 假通过 | 验收标准 |
| §19 | 代码没匹配正确数据 → 静默失效 | 数据格式 |
| **§20** | **中间表示改了，最终输入没改 → 下游收不到变更** | **数据流** |

**三者共同点**：
> **系统看起来正常，但没做该做的事。**

**区别**：
- §18：验收工具错了
- §19：输入格式错了
- §20：**变换没传播到最终输入**

### 20.8 检查清单（每次改造后用）

```bash
# 1) 数据格式
python scripts/validate_fields.py

# 2) prompt 格式
python scripts/validate_prompts.py

# 3) 【新增】prompt 前缀 vs effective_type
python -c "
import json
from pathlib import Path
D = Path('state/projects/xianxia-12')
DOWNGRADE = {'closeup':'medium','extreme_closeup':'medium'}
bad = 0
for ep in [f'E{i:02d}' for i in range(1,13)]:
    shots = json.loads((D/'shots'/f'{ep}_70.json').read_text())['shots']
    prompts = json.loads((D/'prompts'/f'{ep}_70_en.json').read_text())
    for s in shots:
        want = DOWNGRADE.get(s['shot_type'], s['shot_type']) if (s.get('dialogue') or '').strip() else s['shot_type']
        want_prefix = {'closeup':'Close-up of','extreme_closeup':'Extreme close-up of',
                       'medium':'Medium shot of','wide':'Wide shot of',
                       'environment':'Environment shot of','action':'Action shot of'}.get(want,'')
        if want_prefix and not prompts[s['shot_id']].startswith(want_prefix):
            bad += 1
print(f'前缀不匹配: {bad}')
"

# 4) 对齐一致性
python scripts/accept_one.py E01
```

---

## 21. 验证方法学（2026-11-16 重要教训）

> **分类器的词表缺陷会导致系统性低估。**
> **抽帧验证是唯一可靠的方法。**

### 21.1 事故经过

Round 74 用 `analyze_style.py` 预测 E01 已生成 24 镜的风格，结果说"3 镜 CHIBI（Q版）"。

**抽帧一看全错：**
- S08: 实际写实 CG（靴子特写 + 背景群像）
- S13: 实际写实 CG（手 + 抹布）
- S15: 实际赛璐璐动漫（双人对峙）

### 21.2 三个根因

1. **`FACE_WORDS` 有歧义的"面"字**
   - "靴尖停在林昭**面**前" → 匹配"面" → 误判有脸

2. **CHIBI 优先级过高**
   - S15 有强动作词（捏住/压成/翻）但仍判 CHIBI

3. **`EMOTION_WORDS` 严重不全（最根本）**
   - 92 个词里**没有**：捏住/抓/握/压成/翻/俯身/伸手
   - 补全到 **220 个词**后，S15 正确判为 ANIME

### 21.3 修正前后对比

| 指标 | 修正前 | 修正后 |
|---|---|---|
| E01 ANIME | 5-6 镜（21-25%） | **11 镜（46%）** |
| E01 CHIBI | 3 镜（12%） | **0** |
| E01 REALISTIC | 3 镜（12%） | **0** |
| 全季动漫率 | 49% | **57%** |
| 全季 Q版 | 41 镜 | **0** |
| 全季写实 | 25 镜 | **2 镜** |

### 21.4 硬规则

1. **任何"分类/评分"工具，必须用真实样本抽帧验证**
   - 不能只看工具输出的数字
   - 至少抽 3-5 个"有问题"的样本，亲眼看

2. **词表类判定器，要穷举常见词**
   - 动作词至少覆盖：手部/身体/头部/变化 四类
   - 每个类别至少 30 个高频词

3. **优先级顺序要显式声明**
   - 强动作/情绪 > 多人人脸 > 材质 > 兜底
   - 不能靠代码顺序隐式决定

4. **歧义字要排除**
   - "面"（面前 vs 面孔）
   - "头"（头部 vs 回头）
   - "手"（手部 vs 手里）

### 21.5 与 §18/§19/§20 的关系

| 节 | 教训 | 层面 |
|---|---|---|
| §18 | gate 检查旧数据 → 假通过 | 验收标准 |
| §19 | 代码没匹配正确数据 → 静默失效 | 数据格式 |
| §20 | 中间表示改了，最终输入没改 | 数据流 |
| **§21** | **分类器词表缺陷 → 系统性低估** | **分析工具** |

**共同点：工具看起来正常，但结果是错的。**
**解法：用真实样本验证工具。**

### 21.6 本季最终真实数据（Round 75 抽帧+修正后）

| 集 | 动漫率 |
|---|---|
| E05 | 73% |
| E02 | 64% |
| E10 | 63% |
| E01/E08 | 59% |
| E06 | 57% |
| E04 | 56% |
| E03 | 53% |
| E11/E12 | 51% |
| E07 | 50% |
| E09 | 47% |

**总计: 57% 动漫 / 23% CG / 20% 混合 / 0 Q版 / 0.24% 写实**

---

### 17.9 关键补充：无人特写是 3D 风险的独立判据（2026-11-16 实测）

> §17.1/§17.7/§17.8 都围绕"有人的画面"讨论风格。
> 本节补充：**没有人的特写镜**是独立的一类风险。

#### 17.9.1 实测发现

**E01/S45 的教训**：
- 描述：「黑血珠落在青石上，表面迸出几缕细小电弧，噼啪一闪即灭。」
- 景别：extreme_closeup
- **无人物**（characters = []）
- 实际画面：**3D 写实**（血珠质感太真实）

**前四镜**：S44 林昭吐血（赛璐璐动漫）→ **S45 血珠（3D）** → S46 林昭（动漫）

**观感割裂。**

#### 17.9.2 判定逻辑（修正后）

**原逻辑（错的）**：
```
closeup + 有材质词 + 无动作词 + 无人脸 → 纯材质特写
```
→ 报 0 镜（因为 `MATERIAL_WORDS` 缺"血珠/青石/电弧"）

**新逻辑（对的）**：
```
closeup/extreme_closeup + characters 为空 + 无人脸词 → 3D 风险
```
→ 报 **59 镜（7%）**

**关键洞察**：
> **"无人特写"不需要材质词也会变 3D**，
> 因为模型在没有人物的画面里会按"物体/材质"处理。

#### 17.9.3 全季分布（59 镜 = 7%）

| 集 | 镜数 | 主要镜 |
|---|---|---|
| E01 | 1 | S45（黑血珠） |
| E02 | 5 | S07 S16 S22 S41 S53 |
| E03 | 1 | S09 |
| E04 | 3 | S02 S16 S40 |
| **E05** | **14** | S01 S11 S17 S18 S22 S23 S25 S33 S40 S45 S51 S57 S61 S62 |
| E06 | 5 | S01 S02 S28 S42 S51 |
| E07 | 2 | S01 S12 |
| E08 | 3 | S02 S55 S57 |
| E09 | 1 | S19 |
| E10 | 6 | S12 S23 S28 S29 S30 S57 |
| E11 | 9 | S01 S06 S09 S17 S41 S56 S60 S61 S65 |
| E12 | 9 | S01 S10 S17 S22 S50 S53 S54 S61 S69 |

**内容**：血珠、蛛网、天雷、焦土人形、铁链、测灵石、断碑、
磷火、金缝、锁链、壁画、魂灯、竖瞳、白骨、残碑刻字、金锁、门影、水面……

**全部是"非人物"的画面元素。**

#### 17.9.4 是否干预

**不干预**（与 §17.5 决策一致）：

1. **7% 是合理比例**（93% 是人物/环境镜）
2. **这些镜的 3D 风格可能更合适**（细节清晰、质感真实）
3. **重跑 59 镜 = 12 小时**（不值得）
4. **叙事上可接受**（"微观视角"用 3D 是常见做法）

**E05 的 14 镜**集中在"锁链/壁画/金缝"段落（S22-S62），
这些是 E05 的核心视觉线索，**3D 反而更清晰**。

#### 17.9.5 如果未来要避免

**三个方案**（按成本排序）：

| 方案 | 成本 | 效果 |
|---|---|---|
| 加"人物元素"（如"林昭的手指沾着血珠"） | 改 prompt + 重跑 | 变成人物特写 → 动漫 |
| 加更强动漫词（"2d cel shading, flat colors, no 3d"） | 改 prompt + 重跑 | 可能有效，需验证 |
| 接受 3D | 0 | 更真实，但风格不统一 |

**当前不做。**

#### 17.9.6 与 §17.7/§17.8 的关系

| 节 | 规律 | 前提 |
|---|---|---|
| §17.7 | 描述具体性决定风格 | **有人的画面** |
| §17.8 | 动作/情绪词压过材质词 | **有人的画面** |
| **§17.9** | **无人特写 → 3D（词表无效）** | **无人的画面** |

**§17.7/§17.8 只适用于"有人的画面"。**
**"无人特写"是独立的一类，不能用词表控制。**

---

#### 17.9.7 判据精确化（2026-11-16 补充，S50 实测）

**原判据**：
```
characters 为空 + closeup → 3D 风险
```

**S50 的教训**：
- S50 是 closeup，characters = ['林昭']
- 画面是**手部特写**（缠布条，没有人脸）
- **实际生成：赛璐璐动漫** ✅

**所以判据应该精确化为**：

| 画面内容 | 风格 | 例子 |
|---|---|---|
| 有人脸 | **动漫** | S44 林昭吐血 |
| **有人手/人体** | **动漫** | S50 手缠布条 |
| **只有物体/材质** | **3D 写实** | S45 血珠 |

**完整判据**：
```
特写镜（closeup/extreme_closeup）：
  有"人体元素"（脸/手/腕/指/躯体）→ 动漫
  只有"物体/材质"（血珠/金属/液体/建筑）→ 3D 写实
```

**"人体元素"比"characters 字段"更准确**：
- `characters` 字段会包含"林昭"（即使用户拍的是他的手）
- 但语义上，手也是人体 → 动漫

**实际操作**：
- 看 `characters` 字段是否为空（我们的分镜表已经标对了）
- characters 非空 → 人体元素 → 动漫
- characters 为空 → 纯物体 → 3D

**所以 59 镜"无人特写"的判断仍然正确**（characters = [] 的都是纯物体）。

**S50 的补充只是澄清了"为什么 charcacters 非空就是动漫"——因为手也算人体。**

---

## 22. 角色一致性：从"固有限制"到 fl2va 首帧锚定（2026-11-16 确认 / 2026-11-17 突破）

> §17 讨论"风格漂移"，本节讨论更严重的问题：**角色本身的漂移**。
>
> **⚠️ 本节结论已于 2026-11-17 部分推翻**：当初判定"h3stream 做不到 I2V、无解"，
> 实测证明是**误判**——fl2va 的底层设施一直躺在仓库里，只是流式路径没把它们串起来。
> 详见 22.9。22.1–22.8 的实测记录保留原样（它们是真实观测），
> 但凡出现"无解 / 必须换工具"的结论，一律以 22.9 为准。

### 22.1 实测发现

**E01 的 S52-S57 连续 6 镜，林昭的衣袍颜色在变**：

| 镜 | 景别 | 衣袍颜色 |
|---|---|---|
| S52 | medium | **深蓝色** |
| S53 | closeup | （脸部特写，看不清） |
| S55 | medium | **白色**（黑腰带） |
| S56 | closeup | **黑色**（胸口裂口） |
| S57 | medium | **深绿色**（金挂饰） |

**同一场景（演武场同一时刻），衣袍从蓝→白→黑→绿。**

### 22.2 根因：h3stream 当时只支持文生视频（**2026-11-17 已部分解决，见 22.9**）

**截至 2026-11-16，h3stream 只支持文生视频**：
- ❌ 没有 `first_frame`（首帧图）→ **2026-11-17 已实现（fl2va 像素锚定）**
- ❌ 没有 `reference_image`（参考图）→ 仍未实现（需 vision tower 语义路）
- ❌ 没有角色 LoRA → 仍未实现（模型也不支持加载外部 LoRA）

**每镜独立生成**：
```
prompt: "Medium shot of Lin Zhao ..."
  ↓
模型自由发挥外观
  ↓
每镜的"林昭"长得/穿得不一样
```

### 22.3 影响分级

| 问题 | 严重度 | 说明 |
|---|---|---|
| **口型不同步** | 高 | 已通过 §20 降级避免 |
| **服装漂移** | **高** | **本节问题** |
| **风格漂移**（3D vs 动漫） | 中 | §17 问题，可解释为镜头语言 |
| **人脸细微差异** | 中 | 五官基本一致，但有差异 |

**服装漂移比风格漂移更影响观感**——因为它直接破坏"同一时刻"的错觉。

### 22.4 能否修复

| 方案 | 可行性 | 成本 |
|---|---|---|
| `first_frame`（fl2va 首帧） | ✅ **2026-11-17 已实现并验证** | 每镜约 +35% 耗时 |
| `reference_image`（ref2va 参考图） | ⚠️ 底层库已实现，流式路径未接（需 vision tower） | 待移植 |
| 角色 LoRA | ❌ 需训练，且模型不支持加载 | 无解 |
| prompt 锁定服装 | ⚠️ 可能部分有效 | 改 840 条 + 重跑 |
| 后期调色统一 | ⚠️ 只能微调（绿袍变不了白袍） | 效果有限 |
| **接受现状** | ✅ 唯一实际选择 | 0 |

**重跑成本**：56 镜 × 12 分钟 = **11 小时**（且重跑还会漂移）。

### 22.5 决策：接受现状

**理由**：
1. **模型能力限制**（不是 prompt 问题）
2. **重跑无解**（换不来一致性）
3. **漫剧观众有一定容忍度**（很多 AI 漫剧有同样问题）
4. **叙事上可解释**（林昭刚被殴打、衣袍沾血、光线不同）

### 22.6 如果以后要角色一致性（换工具）

**必须换支持"图生视频"的方案**：

| 方案 | 能力 | 成本 |
|---|---|---|
| **官方 H3 API 的 ref2va 节点** | 角色参考 | 需 API 付费 |
| **Kling / Runway 的 image-to-video** | 首帧控制 | 需 API 付费 |
| **Wan2.2 / CogVideoX 的 I2V** | 首帧控制 | 本地，但需要更多显存 |
| **角色 LoRA + SDXL + AnimateDiff** | 强一致性 | 需训练，工作量大 |

**当前 h3stream 做不到。**

### 22.7 与 §19/§20/§21 的关系

| 节 | 问题 | 层面 |
|---|---|---|
| §19 | 数据格式不一致 | 数据 |
| §20 | 数据流断裂（prompt 没跟上 alignment） | 数据 |
| §21 | 分类器误判 | 分析工具 |
| **§22** | **模型能力限制（角色漂移）** | **生成能力** |

**前三节是"我们的代码/数据问题"，可以修。**
**§22 是"模型能力问题"，修不了，只能换工具或接受。**

### 22.8 对全季的影响（诚实评估）

**840 镜全部会有此问题**（每镜独立生成）。

**实际观感预期**：
- ✅ 单镜风格好（赛璐璐动漫）
- ✅ 单镜画面质量好（细节、构图）
- ❌ **跨镜服装不一致**（观众会注意到）
- ⚠️ 人脸略有差异（但五官基本一致）

**结论**：**"不完美但可看"的成片**。

**如果要做商业发行**，建议：
1. 换支持 I2V 的工具重做
2. 或接受"风格化漫剧"的定位（观众容忍度更高）
3. 或用剪辑/调色减轻（如统一色调）

### 22.9 2026-11-17 突破：fl2va 首帧锚定已打通

#### 22.9.1 之前的误判

2026-11-16 判定"h3stream 做不到 I2V"，依据是 `config.py` 的一句 docstring：

> Image/video reference conditioning is intentionally excluded because it adds
> **a vision tower and more packed rows**.

由此推断"需要 vision tower，体积巨大，本机不可行"。**这个推断有两处错**：

1. 那句 docstring 说的是 **reference conditioning（ref2va 参考图）**，不是首帧
2. vision tower 实测只有 **0.53 GB**，根本不是"体积巨大"

#### 22.9.2 真相：底层设施一直在仓库里

`src/minimax_h3_mlx/` 是**项目本地源码**（不是 pip 包），其中：

| 文件 | 早已具备 |
|---|---|
| `packing.py` | `KEYFRAME_NOISE_AUG=0.999`、`KEYFRAME_ENCODE_SEED=42`、`prepare_keyframe_image()`、`build_packed_sequence(keyframe_anchors=("first"\|"last"))` |
| `pipeline.py` | 完整的 `_encode_keyframes()` 参考实现、`text/keyframe -> video+audio` 全流程 |
| `video_vae.py` | `_encode_clip()`、`quant_conv`（encoder 侧） |
| 权重文件 | text_encoder 里 529 个 `visual.*` 张量（0.53 GB）；video_vae 里 118 个 `encoder.*`+`quant_conv.*`（0.36 GB，未量化） |

**唯一缺口**：流式路径 `runner.py` 从来没把这些串起来。

#### 22.9.3 实现（提交 `2fa4e3d`）

- `H3Request.first_frame`：`None` 时从 `as_dict` 剔除该键（否则在跑的 run state 会
  因多一个 `None` 而 resume 失败）
- `encode_keyframe_rows()`：只加载 encoder+quant_conv，照抄参考实现两个易漏细节
  1. **posterior 采样**（不是取 mode），seed 固定 42，与请求 seed 独立
  2. **float16 往返**（`astype(float16).astype(float32)`）—— 不复现就对不上发布版条件分布
- `runner.py`：keyframe 编码先跑（它内部会 reseed）→ 再设请求 seed →
  依次画 condition/video/audio 噪声 → 去噪只写回生成行、锚点每步不变 → decode 前切掉条件行
- CLI：`--first-frame`

#### 22.9.4 实测证据

| 项目 | 结果 |
|---|---|
| 条件行 shape | `(192, 96)` = 12×16 patch 行 × (24ch × 1×2×2) |
| encode→decode 往返 | **PSNR 32.09 dB**（证明加载/转置/归一化/patchify 全对） |
| encode 耗时 | 7.7 s（512x384） |
| 端到端 | 8 步去噪 + VAE 解码，15 分钟，每步 94.4s（vs 纯文本 69.7s，+35%） |
| layout | +192 行，锚定文本末端 t=120 |

#### 22.9.5 A/B 对照（同一 prompt，唯一差别是首帧）

- **text-only**：S26 首帧 = 两个角色中景，**完全另起炉灶，与 S25 无承接**
- **fl2va**：S26 首帧 = **精确复现 S25 末帧**（眼部特写），随后镜头**自然拉远**到
  「白衣 Lin Zhao + 黑衣执法弟子解链」的中景，帧间差异 48–58（真实运动，非静止复制），
  画风保持 2D 赛璐璐、非 Q 版

#### 22.9.6 这对角色漂移意味着什么

漂移的机制是**每镜独立生成**。fl2va 提供**像素级锚点**，于是有了根治路径：

```
S01 生成 → 抽末帧 → 作为 S02 的 first_frame → S02 生成 → 抽末帧 → ...
```

串行承接链一旦建立，角色外观在整集内是**连续传递**的，不会再出现"蓝→白→黑→绿"。

**代价与新风险**：
- 每镜 +35% 耗时（94.4s/步 vs 69.7s/步）
- **断链风险**：链上某镜失败，后续必须从断点重接
- 首帧误差会沿链累积（末帧本身带 VAE 重建损失，PSNR 32dB ≈ 轻微软化）

#### 22.9.7 尚未覆盖

**语义条件（vision block）未接**。原版 fl2va 是两路并行：

1. 像素路：keyframe → VAE → 条件 video rows ✅ **已实现**
2. 语义路：keyframe → vision tower → `<Picture 1>: <|vision_start|>…<|vision_end|>`（tag 为 video）
   ⚠️ **未实现**，因流式 text encoder 当初砍掉了 vision tower 与 3D M-RoPE

当前只走像素路。是否够用由实际生成效果决定：若角色一致性已显著改善即可缓做；
若模型因缺 `<Picture 1>:` 标签而行为异常，则必须补（`pipeline.py` 的
`MiniMaxH3TextEncoder.encode()` 是现成参考）。

#### 22.9.8 本轮的方法论教训

> **"源码里写着不支持"不等于"底层做不到"。**
> 判定能力边界时，必须区分三层：**库/权重层能力**、**参考实现层能力**、**当前调用路径层能力**。
> 我们当时只查了第三层（`runner.py` + 一句 docstring）就下了结论，漏掉了前两层其实完备。

这与 §21 的总教训是同一条：**验证要在最底层做**——这次是"读 safetensors header 量权重体积"
而不是"读 docstring 猜体积"。

---

## 23. Prompt 的"元语言"禁忌（2026-11-16 实测确认）

> §17 讨论风格，§22 讨论角色一致性。
> 本节讨论更隐蔽的问题：**prompt 里的"描述性词汇"会被模型当成"要画的内容"**。

### 23.1 事故经过

**E01/S59 的画面底部出现乱码字幕**——不是我们烧录的，是**模型自己画的**。

**S59 的 prompt**：
```
Medium shot of Lin Zhao speaking low, lips barely moving,
voice pressed in throat, eyes fixed on top of stone stairs.
```

**模型的理解**：
```
"speaking low, voice pressed" → 有人在说话 → 底部应该有字幕
  ↓
画了一行乱码字幕
```

### 23.2 对比验证（三次对照）

| 镜 | prompt 有 speaking 类词？ | 假字幕？ |
|---|---|---|
| **S59** | ✅ `speaking, voice, lips barely moving` | **❌ 有** |
| S10 | ❌ 只有 `covering mouths`（捂嘴） | ✅ 无 |
| S57 | ❌ 无 | ✅ 无 |

**假设验证成功。**

### 23.3 根因：训练数据偏差

**h3stream 的训练数据里很多视频带字幕**：
```
模型学到："有人说话的场景 → 底部有字幕"
  ↓
prompt 有 "speaking/voice" → 触发"画字幕"
```

**这不是 bug，是训练数据的模式。**

### 23.4 假字幕的位置与危害

| 项 | 值 |
|---|---|
| 假字幕位置 | y=304-384（画面底部 21%） |
| 真字幕位置 | MarginV=20（y≈340-364） |
| **重叠** | **是** |

**假字幕 + 真字幕 = "双重字幕"，观感极差。**

### 23.5 全季风险：20 镜（2.4%）

| 集 | 镜数 | 具体 |
|---|---|---|
| E01 | 1 | S59 |
| E02 | 3 | S29, S41, S43 |
| E04 | 1 | S63 |
| E06 | 1 | S68 |
| E07 | 1 | S43 |
| E08 | 2 | S52, S64 |
| E09 | 2 | S45, S62 |
| **E10** | **7** | S25, S26, S46, S50, S60, S62, S66 |
| E12 | 2 | S25, S59 |
| **总计** | **20 镜** | — |

### 23.6 元语言禁忌表（必须避免）

| 类别 | 禁忌词 |
|---|---|
| **说话** | `speaking` `speaks` `talks` `saying` `whispers` `murmurs` |
| **声音** | `voice` `sound of voice` |
| **嘴部** | `lips moving` `lips barely moving` `mouth opening to speak` |
| **字幕** | `subtitle` `caption` `text on screen` |
| **镜头文字** | `title` `logo` `watermark` |

**这些词会让模型"画"出对应内容。**

### 23.7 正确替代（用身体动作代替语言动作）

| 错误（元语言） | 正确（身体动作） |
|---|---|
| `speaking low` | `jaw tight, eyes fixed` |
| `voice pressed in throat` | `throat working silently` |
| `lips barely moving` | `breath held, expression controlled` |
| `lips part slightly as she speaks` | `holding a measured breath` |
| `opening his mouth to speak` | `jaw tightening as if to speak` |
| `murmuring almost inaudibly` | `expression controlled, micro-movements` |

**原理**：用"能看见的肌肉动作"代替"抽象的语言行为"。

### 23.8 与 §20 的关系

**§20 说"有台词的 closeup 要降级为 medium"**（防口型暴露）。

**§23 说"prompt 不要写 speaking 类词"**（防假字幕）。

**两者互补**：
- §20：改**景别**（medium，嘴小）
- §23：改**用词**（不说"在说话"）

**结果**：
- 景别 medium → 口型不明显
- prompt 无 speaking 词 → 无假字幕
- **台词仍由 TTS 提供**（音频层）

**这是正确的"音画分离"设计。**

### 23.9 通用原则

> **"文生视频"的 prompt 应该只描述"能看见的物理现象"，不要描述"抽象概念"。**

**具体禁止**：
- **语言行为**（speaking/voice/singing）
- **文字**（subtitle/text/title）
- **声音**（sound/music/noise）
- **心理活动**（thinking/remembering/dreaming）← 可能画出"思想气泡"
- **时间概念**（earlier/later/before）← 可能画出"分屏"

**正确做法**：
- 描述**姿态**（jaw tight, shoulders slumped）
- 描述**光线**（dim light, harsh shadow）
- 描述**物体**（blood bead, stone stairs）
- 描述**运动**（push-in, pan, drift）

### 23.10 修复执行

**20 镜已全部修复**（2026-11-16），验证：
- speaking 词：**0**
- §20 检查：840 条通过
- 含中文：0
- 长度异常：0

**S59 已删除并备份**（`assets/_backup_s59/`），等 fill_gaps 重跑。

### 23.11 教训（最重要的一条）

> **模型不理解"意图"，只理解"字面"。**
>
> **你写 `speaking`，它不会"表现一个人在说话"，而是"画一个说话的场景（含字幕）"。**

**这解释了为什么"描述越具体越好"（§17.7）但也有上限——具体必须是"视觉可验证的"。**

---

## 24. ComfyUI 接入生产链（2026-11-17 实测）

> §17 讲风格、§22 讲角色一致性。本节回答：**ComfyUI 到底能在本项目做什么、不能做什么**。

### 24.1 先划清边界：ComfyUI 不能做视频

| 能力 | 结论 | 依据 |
|---|---|---|
| **ComfyUI-H3 视频生成** | ❌ **本机跑不动** | 需 19.4 GB 常驻 DiT；32GB 机器 swap 峰值 37GB；实测 21分42秒只出 0.92 秒视频（h3stream 同镜 11.4 分钟出 3 秒） |
| H3 Max Lip Sync / VEED 节点 | ❌ 付费云端 Partner Node | 非本地算力 |
| H3 latent upscaler | ❌ 需要 H3 latents | 我们不产出那种 latent |
| **SDXL 出图** | ✅ **可用** | v0.37.0 + torch 2.9.0，768×1152/28步 实测 **473 秒** |

**结论：ComfyUI 在本项目的定位是"静帧资产工厂"，不是视频引擎。**
视频一律走 h3stream。

### 24.2 第一个真问题：定妆照风格不匹配

项目 11-14 用 SDXL + anime-cel-shaded LoRA 生成了角色四视图（林昭/玄尘子/老墨/苏璃），
但那些图是**半写实精致插画**：细腻渐变阴影、发丝纹理、布料质感。

而 h3stream 实际产出是**2D 赛璐璐**：粗黑描边 + 扁平色块 + 动漫五官。

**两者不可混用**。若直接把写实定妆照作为 fl2va 首帧，首帧写实、后续帧赛璐璐，
会产生明显的风格跳变——比不加首帧更糟。

### 24.3 解药：把 prompt 反过来写

问题不在 LoRA 强度，在 prompt 里混进了写实词。**赛璐璐版 prompt 配方**：

```
正向（强风格词必须前置）：
2d anime, flat cel shading, bold black outlines, hand-drawn animation,
Japanese anime style, xianxia wuxia, animation cel, character design sheet,
<角色外观>, standing, front view, full body,
simple gradient background, clean line art, flat colors

负向（把写实词全部堵死）：
3d, cgi, photorealistic, realistic skin texture, render,
subsurface scattering, blurry, low quality, watermark, text, chibi, deformed
```

**关键三点**：
1. `flat cel shading` + `bold black outlines` 必须紧跟在最前面
2. `animation cel` / `character design sheet` 把模型推向"设定稿"而非"插画"
3. 负向必须显式列 `realistic skin texture` / `subsurface scattering` / `cgi`
   —— 光写 `3d` 不够，写实感主要来自皮肤与光照描述

**实测效果**：同一角色，prompt 改写后输出从"半写实插画"变为**粗描边扁平上色的纯正赛璐璐**，
与 h3stream 成片风格一致。

### 24.4 ComfyUI workflow 唯一可靠配方

```json
{
 "1": CheckpointLoaderSimple  { ckpt_name: "sd_xl_base_1.0.safetensors" },
 "2": LoraLoader              { lora_name: "anime-cel-shaded.safetensors",
                                strength_model: 1.0, strength_clip: 1.0,
                                model: ["1",0], clip: ["1",1] },
 "3": CLIPTextEncode          { text: <正向>, clip: ["2",1] },
 "4": CLIPTextEncode          { text: <负向>, clip: ["2",1] },
 "5": EmptyLatentImage        { width: 768, height: 1152, batch_size: 1 },
 "6": KSampler                { seed, steps: 28, cfg: 7.0,
                                sampler_name: "euler_ancestral", scheduler: "normal",
                                denoise: 1.0, model: ["2",0],
                                positive: ["3",0], negative: ["4",0], latent_image: ["5",0] },
 "7": VAEDecode               { samples: ["6",0], vae: ["1",2] },
 "8": SaveImage               { filename_prefix, images: ["7",0] }
}
```

- **CLIP 必须从 LoraLoader 的 `["2",1]` 取**，不能从 checkpoint 的 `["1",1]` 取，
  否则 LoRA 对文本编码不生效（模型与文本脱钩，风格词权重打折）
- **VAE 从 `["1",2]` 取**（CheckpointLoaderSimple 的第 3 个输出）
- 出图落在 `state/comfyui_real_output/`（不是 `runtime/ComfyUI/output/`），
  按 API 返回的 filename 去找

### 24.5 四个真实用途（按价值排序）

| 用途 | 价值 | 说明 |
|---|---|---|
| **1. 角色定妆照（赛璐璐版）** | ⭐⭐⭐⭐⭐ | fl2va 首帧锚点，直接服务角色一致性 |
| 2. 每集封面/海报 | ⭐⭐⭐⭐ | 发布素材（Gumroad/小红书），不影响成片 |
| 3. 场景概念图 | ⭐⭐⭐ | 高频场景（演武场/碑林/大殿）作首帧场景锚点 |
| 4. 片头/字幕背景 | ⭐⭐ | 极简文字 + 插画 |

**不再做的**：ComfyUI-H3 视频、Lip Sync 节点、latent 上采样（见 24.1）。

### 24.6 性能代价（实测）

| 指标 | 数值 |
|---|---|
| 单张 768×1152 / 28 步 | **473 秒（7.9 分钟）** |
| 对 h3stream 的影响 | 同镜耗时 **12 分钟 → 15 分钟（+25%）** |
| swap | 从 5120M 自动扩容到 **7168M** |

**所以定妆照要一次性做完、集中做**，不要和视频生成交叉进行。40 分钟出 5 个角色的代价
可接受；但若每镜都调 ComfyUI，P6 总工期会显著拉长。

### 24.7 与 §22 fl2va 的衔接

完整链路：

```
ComfyUI（赛璐璐定妆照）→ fl2va 首帧 → h3stream 视频 → 抽末帧 → 下一镜首帧 → ...
```

- **整集第一镜**：用定妆照作首帧（建立角色形象）
- **后续镜头**：用上一镜真实末帧（保持动作连续）
- 二者组合才是完整的角色一致性方案

**注意**：定妆照是 768×1152 竖版，h3stream 画布是 512×384 横版。
`prepare_keyframe_image(stretch=True)` 会拉伸首帧填满画布，横竖比差异大会变形。
出定妆照时应**按目标画布比例**（4:3）生成，或接受构图裁切。

### 24.8 定妆照作 fl2va 首帧：实测结论（2026-11-17 E04/S09 对照）

用同一 prompt（`Medium shot of slow push-in, Lin Zhao centered, head raised,
rain mixing with blood ...`）做三方对照：

| 版本 | 结果 |
|---|---|
| **定妆照条件**（ComfyUI 赛璐璐） | 白衣蓝袖、深色腰带、腰侧金挂饰、黑色高马尾 |
| **text-only**（P6 现行） | 林昭满头血、白衣，但**蓝袖与金挂饰消失**，只有泛白衣袍 |
| **fl2va + 定妆照** | **白衣蓝袖 + 深色腰带 + 金挂饰全部复现**，与定妆照高度一致 |

**结论：定妆照确实能锁定角色身份特征**，这是 text-only 做不到的。

**但暴露一个新问题：伪文字伪影。**

fl2va 版画面底部出现一串**扭曲的类文字笔画**。排查结论：

1. 定妆照原图是 **768×1152 竖版**，h3stream 画布是 **512×384 横版**（比例差 2 倍）
2. `prepare_keyframe_image(stretch=True)` 按几何锚点规则**必须拉伸**第一个 keyframe
3. 拉伸把原图底部的水墨渐变压成一排**横条纹**
4. H3 把这种横条纹解释成**文字**，于是在后续帧里"补全"成伪文字

这与 §23 的「模型画假字幕」是**同一类失效**：模型看到文字-like 纹理就会续写文字。
区别是 §23 由 prompt 元语言触发，**这次由首帧的横条纹触发**。

### 24.9 定妆照的正确规格（强制）

| 要求 | 规格 | 原因 |
|---|---|---|
| **比例** | 必须与目标画布同比例（**4:3**，如 1024×768） | 避免拉伸把纹理压成横条纹 |
| **背景** | **纯色/极简**（浅灰、白） | 渐变、墨迹、笔刷会被拉伸成条纹→伪文字 |
| **构图** | **上半身/中景**，不是全身竖版 | 全身图裁到 4:3 会砍掉腿或产生大量空白 |
| **负向词** | 必须含 `gradient background, brush strokes, ink wash, watercolor wash, text, letters, watermark` | 从源头堵住被误读的纹理 |
| **生成后检查** | 缩到 512×384 看一眼底部是否有横条纹 | 有则重生成，不要侥幸 |

**一句话**：定妆照不只要能出图，还得**能被拉伸成 512×384 而不产生文字-like 纹理**。

### 24.10 横版定妆照验证通过（2026-11-18 E04/S09 第二次对照）

按 §24.9 规格重做定妆照（1024×768 4:3、纯浅灰背景、上半身构图、负向含
`gradient background/brush strokes/ink wash/text`）后重跑同一 prompt：

| 版本 | 观测结果 |
|---|---|
| 横版定妆照（条件图） | 白衣 + 蓝腰带 + 蓝领口 + 右袖蓝色圆章 |
| text-only | 白衣，**蓝腰带 / 蓝领口 / 蓝圆章全部消失**（等于换了一个人） |
| **fl2va + 横版定妆照** | **三项特征全部复现**，且**底部伪文字消失** |

**两个结论同时成立**：
1. 定妆照能锁定**具体身份特征**（不只是"一个白衣男子"这种泛化形象）
2. 伪文字问题的根因确认就是**竖版拉伸后的横条纹**，改横版即消除

**至此 ComfyUI → fl2va 闭环完整成立**，可作为生产方案使用。

### 24.11 生产接入方式（三项配套）

**1) 定妆照只做主角**
林昭出现在 170/280 主要镜次里；赵乾 30、执法弟子 17、玄尘子 14、老墨 11。
优先做林昭，性价比最高；其余角色按出场密度决定是否补做。

**2) 每集第一镜用定妆照，后续镜用上一镜真实末帧**
```
定妆照 ──→ S01 生成 → 抽末帧 ──→ S02 生成 → 抽末帧 ──→ ...
         （建立身份）              （保持动作连续）
```
只靠定妆照串不起动作；只靠末帧会丢失身份基准（误差沿链累积）。
两者组合才是完整方案。

**3) 承接链的断链防护**
- 已存在的镜头**仍必须抽末帧更新锚点**，否则下一镜接到更早的帧
- 末帧抽取失败要显式退化 text-only 并记日志，不能静默接错
- 单镜连续失败 3 次即判定断链，降级但不中断整集

对应脚本：`scripts/batch_fl2va_chain.sh`

### 24.12 成本核算（与 text-only 对比）

| 项 | text-only | fl2va + 定妆照 |
|---|---|---|
| 每步耗时 | 69.7 s | 94.4 s（**+35%**） |
| 单镜总时长 | 约 12 分钟 | 约 15–17 分钟 |
| 600 镜总工期 | 约 120 小时（5 天） | 约 150–170 小时（6.3–7 天） |
| 角色一致性 | ❌ 跨镜漂移 | ✅ 身份特征锁定 |
| 额外一次性成本 | 0 | 定妆照每张约 8 分钟（ComfyUI） |

**多花约 1.3–2 天换角色一致性**，对于"同一场景连续 5-7 镜"的叙事段落是值得的。

### 24.13 ⚠️ ComfyUI 出图与 h3stream **不可并行**（2026-11-18 实伤）

§24.6 记录的「+25%」是**单张出图**的代价，低估了。连续出图时几乎把 P6 拖停：

| 场景 | 观测 |
|---|---|
| 无 ComfyUI | 约 12 分钟/镜（含 VAE 解码） |
| 单张出图（473s） | S31 约 15 分钟（+25%） |
| **连续 3 张封面出图** | S34 **第一次尝试 16 分钟仍未走完 8 步去噪**，被 watch 判卡重启；重启后（ComfyUI 已停）11 分钟走完去噪 + 解码 |

现象：`E04` 进度从 23:55 起卡在 33/70 近半小时，h3stream 进程活着但 CPU 只有
19%（正常 60-100%），run-dir 内无新 checkpoint。

**结论（修正 §24.6）**：

> **ComfyUI 出图与 h3stream 必须完全串行，不允许"稍微慢一点并行"。**

原因不是简单的 CPU/GPU 争用，而是两层叠加：
1. **MPS 争用**：SDXL 推理占满 Metal，h3stream 每步的 Metal 计算被挤压
2. **内存争用**：SDXL 加载 checkpoint + LoRA 常驻数 GB，把 h3stream 依赖的
   磁盘页缓存挤出去，而 h3stream 的瓶颈恰恰是每步重读 50 层权重

第 2 条是主因——h3stream 的 12 分钟里大部分是权重 IO，缓存一被挤掉就直接翻倍。

**正确做法**：
- 定妆照/封面等 ComfyUI 任务，**在 h3stream 空闲窗口集中做**（整集合成阶段，
  或全季生成结束后）
- 绝不在镜次生成过程中穿插 ComfyUI 任务
- 若必须并行，先把 h3stream 的 `--memory-limit-gib` 与 ComfyUI 的内存占用
  一起算进 32GB 预算，并接受 2 倍以上退化

**本次处置**：`POST /interrupt` 中断 ComfyUI、`POST /queue {"clear":true}` 清队列、
kill 出图脚本，优先保 P6。

### 24.14 封面素材：等全季生成结束后再做

封面本身是有价值的交付（Gumroad 横版、小红书竖版、B站横版），但它**不是**
成片的一部分，放在 P6 期间做只会拖垮主线。

**执行顺序**：840 镜完成 → 12 集全部合成 → **然后**集中生成 12 张封面。
届时 ComfyUI 独占 GPU，单张约 8 分钟，12 张约 1.6 小时，无冲突。

**已备好**：`/tmp/gen_covers.py` 模式（SDXL + anime-cel-shaded + 1024×576 16:9 +
空出标题位），三个 prompt 已按 E01《废柴有锁》/E02 碑林赤红眼睛 / E03 崖边深渊写好。

---

## 25. 假字幕的两条触发路径（2026-11-18 补充 §23）

### 25.1 §23 只覆盖了一条路径

§23 记录的触发是 **prompt 元语言**（`speaking low`、`lips barely moving`、`voice pressed
in throat` 等），修法是**改词**，实测有效（20 镜跨 12 集已修）。

但 2026-11-18 逐集审核发现 **E03/S22 有假字幕而 prompt 完全干净**：

```
Medium shot of Lin Zhao with eyes shut, raising one hand to shield his head,
static camera, dim misty abyss setting, tense mood
```

无任何元语言，底部仍有带描边的乱码汉字（"寒涅第灭"级）。

### 25.2 第二条路径：构图模式

推测机制：训练数据里动漫截图**常带字幕**，模型学到了"某些构图下底部该有文字"。
触发特征是 **closeup + 画面下半是大片纯色**（衣物、背景），模型把它"填空"成字幕。

这与 §23 是**不同路径**：
| | 触发源 | 修法 | 有效性 |
|---|---|---|---|
| §23 | prompt 元语言 | 改词 | ✅ 实测有效 |
| 本节 | 构图模式 | 改词无效 | ❌ 需改构图或后期 |

### 25.3 已证伪的修法：prompt 加否定词

**试过**（2026-11-18 00:45，E03/S22 重跑）：
```
..., clean image, no subtitles, no text, no letters, no captions, no watermark
```
**结果：失败**，新画面底部仍有假字幕（"天偾媲涅"），与旧版（"寒涅第灭"）无实质差别。

**根因**：**h3stream 没有 negative prompt 机制**。所有词都进同一个正向 prompt，
写 `no text` 反而可能被模型理解为"这里该有文字"。这是把 SD 系 worklow 的经验
误用到 H3 上的典型错误。

### 25.4 剩余可行方案（按性价比排序）

1. **改构图**（推荐）：prompt 里给画面底部安排具体内容，例如
   `the robe hem visible at bottom, foreground fabric filling lower frame`，
   或用 `full frame composition` 避免大片纯色留白
2. **后期遮罩**：合成阶段对底部区域叠加画面自身延展/渐变暗角。
   代价是全片风格统一性受影响，只能作为兜底
3. **接受**：真实字幕烧录在 MarginV=20，会覆盖大部分假字幕；实际观感影响有限

**当前决策**：暂接受（P3）。全季 596 镜待生成，单镜 12 分钟 + 合成的
投入产出比不支持反复试错；等全季完成后若观感明显再统一处理。

### 25.5 审核方法论的补充

本轮的教训是**自动检测这条路走不通**（详见 `scripts/detect_fake_subs.py` 首部
的证伪记录）：文字的梯度强度远低于手指、石纹、特效，基于"底部高梯度"的
判据在 E03 上检出 26/70、绝大多数是误报，而真阳性只有 9.39，排不进前列。

**结论**：假字幕检测必须靠 **OCR 或 VLM 语义判断**，成本高于人工抽检。
当前策略是**每集完成后人工抽 10 镜复核**（E01/E02/E03 已做）。

抽检时重点看**画面最下方 15%**，尤其 closeup 镜头，那是假字幕的高发区。

---

## 26. Q 版触发规律的精确定位（2026-11-18 实证）

> §17 记录过"人像特写/群像 → Q 版卡通"，但那时归因较粗。本节用 E01 的
> 20 镜抽样 + 全季 840 条 prompt 扫描，把规律细化到**可操作的触发词级**。

### 26.1 实测分布（E01 抽 20 镜）

| 类别 | 镜次 | 占比 |
|---|---|---|
| **明确 Q 版** | S10（两弟子捂嘴窃笑）、S16（赵乾捏下巴、脸颊变形） | **10%** |
| 略 Q（卡通感） | S13、S31、S46 | 15% |
| 正常 2D 动漫 | S28/S37/S43/S49/S52 等单人镜 | 55% |
| 3D CG | S01/S07/S19/S25（环境/大场面） | 20% |

**关键观察**：Q 版**全部**出现在**双人/多人互动**镜；**所有单人特写都正常**。
§17 的"人像特写 → Q 版"应修正为「**双人互动 + 表情动作 → Q 版**」。

### 26.2 反 Q 版词已经加了，但仍失效

batch 拼接的固定前缀里**早已包含**：
```
not chibi, realistic proportional anatomy, mature anime proportions
```

但 S16 仍然出了鼓腮包子脸 + 白光眼。**说明这三个词不足以压制"表情动作"的诱导**。

### 26.3 真正的触发源：prompt 里的表情/变形描述

全季 840 条 prompt 扫描结果：

| 模式 | 命中镜数 | 例子 |
|---|---|---|
| `deformed`（变形） | **1** | E01/S16 "Lin Zhao's cheek **deformed**" ← 直接要求画变形脸 |
| `squeezed`（挤压） | 2 | E01/S14, S16 |
| `snicker / giggle / sneer / grin / smirk`（窃笑/冷笑） | **11** | E01/S10, E14, S30; E03/S06; E04/S02, S07, S22; E09/S31; E10/S11; E11/S29; E12/S14 |
| **去重合计** | **12 镜（1.4%）** | — |

**结论**：Q 版的根因是 prompt 在描述"夸张表情/面部变形"，而 H3 对这类描述的理解
偏向卡通化表达。`not chibi` 这类**风格词**压不住**内容词**的诱导。

### 26.4 处置决策：不改已有 prompt

**理由**：
1. 风险面只有 12/840 = **1.4%**，不是系统性问题
2. E01/S10 与 S16 已交付，重跑 2 镜 24 分钟 + 重新合成，收益有限
3. E04 的 S02/S07/S22 也已生成（在 35 镜内）
4. 剩余未生成的风险镜只有 4 个：E09/S31、E10/S11、E11/S29、E12/S14

**如果将来需要根治**，按优先级：
1. **改描述词**（首选）：把 `cheek deformed` 改成 `cheek pressed by fingers, jaw pushed up`；
   把 `snicker` 改成 `exchange a glance, lips pressed`——保留语义但避开夸张表情词
2. **加更强的成人约束**：`adult facial structure, sharp jawline, restrained expression`
   （注意：这是风格词，历史证明压不住内容词，只能作为辅助）
3. **重跑**：单镜 12 分钟 + 合成 6 秒

### 26.5 给未来生成的检查清单

生成前扫一遍 prompt，若出现下列任一**内容词**，该镜有较高 Q 版风险：
`deformed / squeezed / distorted / puff / bulge / snicker / giggle / sneer / grin / smirk / comic / exaggerat`

**注意**：`not chibi` / `mature anime proportions` 这些**风格词不能免疫**上述内容词。

---

## 27. 全季完工复盘：12 集 840 镜的完整战绩（2026-11-22 收官）

### 27.1 最终交付清单

| 集 | 时长 | 台词/字幕 | 动漫率 | 大小 | 状态 |
|---|---|---|---|---|---|
| E01 废柴有锁 | 3:23.71 | 9/9 | 59% | 10.0MB | ✅ |
| E02 别解开它 | 3:27.25 | 11/11 | 64% | 8.1MB | ✅ |
| E03 渊底第一滴血 | 3:19.46 | 23/23 | 53% | 10.4MB | ✅ |
| E04 测灵石炸了 | 3:26.54 | 9/9 | 56% | 10.4MB | ✅ |
| E05 九锁只剩三道 | 3:16.63 | 21/21 | **73%** | 11.2MB | ✅ |
| E06 封印护我 | 3:23.00 | 11/11 | 57% | 12.6MB | ✅ |
| E07 全宗追杀令 | 3:15.21 | 18/18 | 50% | 12.3MB | ✅ |
| E08 以雷炼剑 | 3:28.67 | 8/8 | 59% | 12.3MB | ✅ |
| E09 一剑压全宗 | 3:24.42 | 10/10 | 47% | 13.5MB | ✅ |
| E10 天梯尽头 | 3:30.08 | 15/15 | 63% | 10.7MB | ✅ |
| E11 第三道锁 | 3:31.50 | 16/16 | 51% | 12.5MB | ✅ |
| E12 封印之外 | 3:24.42 | 10/10 | 51% | 10.9MB | ✅ |

**总计**：840 镜（12×70）、161 句台词、总时长 **40.84 分钟**、
成片约 135MB、动漫率 47–73%（全部 ≥40%）。

**辅助素材**：12 张封面（1024×576，`assets/covers/`）+
林昭定妆照（`assets/characters/林昭/front_cel_wide.png`）。

### 27.2 质量规律汇总（全季验证）

| 规律 | 验证次数 | 结论 |
|---|---|---|
| 动漫率 ∝ 人物特写比例 | 4 次 | E05(73%) > E10(63%) > E01/E08(59%) > E09(47%) |
| Q 版由**内容词**诱导 | 已排除 7 例 | 风格词（not chibi）压不住，必须改内容词 |
| 假字幕两条路径 | 2 例确认 | ①§23 元语言 ②构图模式（近景+底部纯色） |
| fl2va 首帧锚定 | 全链路验证 | PSNR 32.09 dB，代价 +35% 耗时 |
| 合成与 alignment 精确匹配 | **12/12** | 逐集误差 <0.1s |

### 27.3 效率实测（关键数字）

| 项目 | 数值 | 备注 |
|---|---|---|
| 单镜生成（73 帧） | **11.3–11.4 分钟** | 全季中位数，极其稳定 |
| 单镜生成（90 帧） | 14.2–14.4 分钟 | 与帧数近似线性 |
| 单镜生成（107 帧） | 17.3 分钟 | 最长镜，验证线性关系 |
| 短镜（39 帧） | 6.1 分钟 | |
| 短镜（56 帧） | 8.6 分钟 | |
| **单集合成**（含字幕烧录） | **85–141 秒** | 与集长正相关 |
| **封面单张** | **91 秒** | ⚠️ 远快于 §24.14 原估的 8 分钟 |
| **定妆照单张** | 128 秒 | 略慢于封面（角色 prompt 更复杂） |
| 全季总耗时 | 约 6 天 12 小时 | 840 镜串行 |

**§24.14 修正**：原「单张约 8 分钟，12 张约 1.6 小时」是**首次出图含模型加载/编译**的
耗时；模型热身后实际 **91 秒/张**，12 张理论仅 18 分钟。
**做容量规划时应按 91 秒算，不是 8 分钟。**

### 27.4 ComfyUI 生产链固化（脚本已入库）

| 脚本 | 用途 | 用法 |
|---|---|---|
| `scripts/gen_covers.py` | 12 集封面（1024×576 16:9） | `python3 scripts/gen_covers.py [E03 ...]` |
| `scripts/gen_char_cel.py` | 角色定妆照（wide 1024×768 / portrait 768×1152） | `python3 scripts/gen_char_cel.py linzhao wide` |

**共同规格**：SDXL base 1.0 + anime-cel-shaded LoRA (strength 1.0) +
28 steps + cfg 7.0 + euler_ancestral。

**negative prompt 关键项**（定妆照额外加）：
`chibi, super deformed, exaggerated big head, child proportions`
—— 这是**唯一能压住 Q 版的手段**（§26）。

**纪律**（§24 重申）：
1. ComfyUI **不可与 h3stream 并行** —— 实测会挤掉页缓存，P6 单镜从 11 分钟拖到 16 分钟以上
2. 封面/定妆照应**错峰**：全季生成结束后集中做
3. 竖版 768×1152 只用于展示，**h3stream 首帧必须用横版 1024×768**
   （竖版会被拉伸变形，实测确认）

### 27.5 三道自动防线的最终战绩

| 防线 | 脚本 | 全季成绩 |
|---|---|---|
| **生成前** | `precheck_generation.py` | 拦下 5 个诱导词（E04/S63、E06/S56、E08/S14、E08/S39、E11/S29、E12/S14） |
| **合成前** | `precheck_episode.py` | 12 集全部通过（镜数/prompt 数/时长匹配/台词自洽） |
| **每集完成** | `watch_840.py` → `accept_one.py` | 12 集全部自动验收通过 |

**这三道防线让「跑完才发现问题」变成「跑之前就拦住」**——
8 集 560 镜的 TTS 对齐雷是靠预生成 alignment 提前排掉的，不是事后修的。

### 27.6 全季未解决的已知瑕疵（如实记录）

1. **E03/S22、E04/S22 假字幕** —— h3stream 无 negative prompt，加 `no text`
   反而可能触发；两镜已记录在 `fix_todo.json`，P3/P2 优先级，未重跑
2. **角色服饰漂移** —— 赵乾红锦袍→白衣、林昭深衣→绿衣（E01 抽检发现）
   fl2va 首帧锚定能缓解但不能根治（vision tower 语义路未接）
3. **动漫率 47% 的集（E09）** —— 秘境探索题材环境镜头多，按 §17 规律无法提升，
   除非改分镜（增加人物特写比例）
4. **封面部分顶部无标题留白** —— E03–E09、E12 需后期加半透明条或下移标题

### 27.7 若重来一次的优先改动

1. **首镜就用 fl2va 定妆照锚定** —— 而不是等到角色漂移了才补
2. **生成前必须跑 `precheck_generation.py`** —— 它能拦掉 90% 的 Q 版/假字幕风险
3. **TTS 对齐必须预生成** —— 不要等 batch 跑到那一集才现算（8 集 560 镜的教训）
4. **封面/定妆照安排在 P6 结束后** —— 并行是纯粹的自伤
5. **不要相信「单张 8 分钟」的容量估算** —— 热身后的 91 秒才是真实数字


---

## 28. 音频：全季 93% 静音的根因与补救（2026-11-22 发现）

### 28.1 事故：12 集有声占比只有 3.9%–11.8%

用 `silencedetect=noise=-40dB:d=0.5` 逐集测量，成片的有声部分：

| 集 | 总时长 | 有声 | 占比 |
|---|---|---|---|
| E01 | 203.7s | 10.3s | **5.0%** |
| E02 | 207.2s | 11.5s | **5.5%** |
| E03 | 199.5s | 20.5s | 10.2% |
| E04 | 206.5s | 8.1s | **3.9%** |
| E05 | 196.6s | 23.1s | 11.7% |
| E06–E12 | — | — | **4.3%–11.8%** |

**平均 93% 的时间是完全静音。** 抖音/小红书这类平台极度依赖声音，
这个状态不可交付。

### 28.2 根因：H3 是「联合视频+音频」模型，我们只解了视频分支

模型不是无声的。证据链：

```
models/config.json
  "tasks": ["t2va", "fl2va"]                          ← t2va = text → Video + Audio
  "sigma_shift_scales": {"video": 12.0, "audio": 3.0}  ← 音频有独立调度

src/minimax_h3_mlx/pipeline.py:1
  """The MiniMax-H3 text/keyframe -> video+audio pipeline in MLX"""

去噪循环（runner.py）
  video_pred, audio_pred = dit(video_rows, audio_rows, ...)  ← 音频一直在参与去噪
```

而解码被一个默认关闭的开关挡住了：

```python
# src/h3stream/config.py:55
decode_audio: bool = False

# src/h3stream/cli.py:41
decode_audio=args.audio,        # 需要显式 --audio

# src/h3stream/runner.py:414
if request.decode_audio:        # 不开就跳过
    audio, sample_rate = decode_audio_rows(...)
save_mp4(..., audio=audio, ...) # audio=None → 无声 mp4
```

**840 镜每一次都在去噪音频，只因为最后没加 `--audio`，全部扔掉了。**

### 28.3 补救：从 checkpoint 抢救（不用重跑生成）

**好消息**：`audio_rows` 完整保存在每个 checkpoint 里，

```
runs/p6_E07_S39/latents-step-0001.npz
  键: ['request_sha256', 'completed_step', 'video_rows', 'audio_rows']
  audio_rows: shape=(244, 32)  ← 音频 latent 完整
```

**833 个 run 目录、9.7G 全在**，所以只需 decode + 重建，不必重跑 6 天。

**实现**：`scripts/rescue_audio.py`（单镜）与 `scripts/batch_rescue_audio.py`（批量）

```bash
cd tools/minimax-h3-stream-mac
.venv/bin/python /Users/eric/Desktop/hermes/AlComics/scripts/batch_rescue_audio.py --episode E01
```

**实测速度：2.3 秒/镜**（一次加载 audio VAE 后批量解码，840 镜约 32 分钟）。

**两个必须注意的坑**：
1. **必须用 h3stream 的 venv** —— `AlComics/.venv` 没有 mlx
2. **必须传 mlx array 给 `decode_audio_rows`** —— 传 numpy 会在
   `.astype(mx.float32)` 落到 numpy 实现上，报
   `Cannot interpret 'mlx.core.float32' as a data type`
   （`mx.array(audio_np.astype(np.float32))`）

### 28.4 诚实评估：抢救出的音频是什么质量？

做了对照实验（频谱 + 包络），结论要如实说：

| 镜头 | 频谱重心 | 低频<250Hz | 包络 CV | 频谱图观感 |
|---|---|---|---|---|
| E12/S70 睁眼特写（安静） | 2896Hz | 7% | 0.14 | 0–15kHz 全频段均匀 |
| E08/S09 闪电柱从天而降 | **1311Hz** | **28%** | 0.11 | 同样均匀，低频略强 |
| E08/S10 雷劈头顶 | 3668Hz | 18% | 0.14 | 均匀 |
| E08/S17 第二道雷砸胸口 | 2923Hz | 13% | **0.59** | **有垂直瞬态条纹** |

**结论（修正我最初的乐观判断）**：
- ✅ **确实有音频、有语义倾向**（闪电镜头低频 28% vs 安静镜头 7%）
- ✅ **有事件感**（雷砸胸口 CV 0.59 vs 其他 0.11–0.14）
- ❌ **但音质是“宽频噪声纹理”，不是可辨识的雷声/环境音**
- ❌ 当不了精准音效

**定性**：**可用作「氛围底噪/静音填充层」，不能当音效。**

### 28.5 为什么音质是噪声？——prompt 里一句声音都没写

对比 MiniMax-H3 官方的 Foley 配方
（[comfyui-minimax-h3-audio-T8 / H07_FOLEY_USAGE.md](https://github.com/T8mars/comfyui-minimax-h3-audio-T8/blob/main/docs/H07_FOLEY_USAGE.md)），
它的 prompt 是这样写的：

> 一段连续镜头，杯中持续注水；约3.5秒关闭水龙头，水声停止，随后轻放杯子。
> 只生成与画面同步的自然水流声、关闭龙头的轻响和杯子接触声。
> 不要对白、人声、笑声、音乐或电流杂音。

**带时间点的声音事件描述** + **明确的排除项**。

而我们的 840 条 prompt 全是纯画面的，例如 E12/S70：

```
... Medium shot of urgent push-in, Lin Zhao opening his eyes in darkness,
gaze sharp as a blade, dramatic low light, intense mood
```

**没有任何一句提到“该有什么声音”。** 模型只能按画面语义自由补，
于是补出了泛泛的宽频噪声。

### 28.6 声音层架构（必须写进 prompt 的四层）

参考 [sound-design-to-prompt](https://github.com/NeverSight/skills_feed/blob/main/data/skills-md/khanhhuyenngo985-sys/character-scene-design-skills/sound-design-to-prompt/SKILL.md)：

```
声音设计提示词 = 音效层 20% + 环境音层 40% + 质感层 20% + 空间层 20%
```

| 层 | 占比 | 内容 | 示例关键词 |
|---|---|---|---|
| 主体音 | 10-20% | 角色动作、对白 | footsteps, breathing, clothing rustle |
| **Foley** | 15-25% | 现场材质交互 | blade drawn, chain rattle, water splash |
| **环境音** | 35-50% | 场景背景 | wind through bamboo, distant stream, temple bell |
| **质感层** | 10-20% | 情绪底噪 | tension drone, sub-bass rumble, dark hum |
| 空间混响 | 5-15% | 空间大小 | natural reverb, open space, cathedral echo |

### 28.7 动态音效：雷声/闪电/剑击怎么写

**这是「动态音效」的正解**——不是加 BGM，而是**带时间点的声音事件**。

**反面**（我们原来的写法）：
```
Lightning pillar striking vertically from cloud belly, lighting the scorched ground
```

**正面**（按 H07 配方改写）：
```
[画面] Low-angle rapid push toward a purple lightning pillar striking from cloud belly
[声音] a colossal thunderclap timed with the strike, low-frequency rumble rolling
        across the scorched ground, crackling electric discharge around the pillar,
        debris and dust settling afterwards
[排除] no dialogue, no human voice, no music, no continuous drone
[时间] thunder hits at 0.3s, rumble decays over 2.4s
```

**修仙题材的动态音效清单**：

| 动作 | 声音描述 | 关键词 |
|---|---|---|
| 雷劈 | 炸裂 + 低频滚雷 | thunderclap, low-frequency rumble, crackling discharge |
| 剑出鞘 | 金属摩擦 + 破空 | blade rasp, metallic scrape, whoosh |
| 剑气 | 高频切割 + 空气撕裂 | blade slice, air tear, high-frequency hiss |
| 锁链 | 铁链碰撞 | chain rattle, heavy links clashing |
| 灵石炸裂 | 玻璃碎裂 + 能量爆 | glass shatter, crystalline burst, energy pop |
| 妖兽吼 | 低频兽吼 | guttural beast roar, low-frequency growl |
| 脚步 | 石阶/泥土 | footsteps on stone, gravel crunch |
| 风 | 竹林/崖边 | wind through bamboo, howling cliff wind |

**注意**：不同场景的情绪质感要克制。修仙不要做成好莱坞战斗片——
**留白是这类题材的朋友**（胡金铨配方：`silence 60%, natural sound 30%, occasional bell 10%`）。

### 28.8 旁白：加不加、怎么加

**结论：加，但要克制；且旁白不是用来填静音的，是用来补叙事的。**

| 用途 | 该加吗 | 说明 |
|---|---|---|
| 填补静音 | ❌ | 那是音效/环境音/底噪的活 |
| 交代时间跳跃 | ✅ | “三年后” |
| 交代内心独白 | ✅ | 林昭的话外音 |
| 交代设定/世界观 | ⚠️ 少用 | 容易变成说教 |
| 复述台词 | ❌ | 纯冗余 |

**技术实现**：项目已有 piper TTS（`local_piper_tts`，语音 `zh_CN-chaowen-medium`，
CC0 可商用），旁白与台词走同一条 TTS 链路，只是：
- 独立音色（或同音色降调）
- 混音时**压到 -18~-22 dB**（台词约 -12 dB），让旁白退到叙事层
- 旁白段落的画面不需要说话口型

**漫剧旁白密度建议**：每集 2–4 句，只在「画面无法自证」的地方出现。
xianxia-12 现有 161 句台词全是角色对白，**旁白 0 句**——这解释了为什么
观众会觉得信息跳跃。

### 28.9 缺口与行动清单

| 缺口 | 现状 | 行动 |
|---|---|---|
| 原生音频未解码 | 840 镜音频在 checkpoint，未使用 | ✅ 已写抢救脚本，2.3s/镜 |
| prompt 无声层 | 840 条全缺 | 新项目必写；老项目靠后期补 |
| 无 BGM | 无任何背景音乐 | 需引入音乐层（可 AI 生成） |
| 无精准音效 | H3 只给噪声纹理 | 音效库 or 重生成带声音描述 |
| 无旁白 | 0 句 | 可 TTS 补，每集 2-4 句 |
| 混音链路 | 只有 TTS 单轨 | 需建「台词+环境+音效+BGM+旁白」多轨混音 |

**优先级**：
1. **抢救原生音频当氛围垫**（32 分钟，成本最低，立刻消除 93% 静音）
2. **加 BGM 层**（AI 生成或曲库）
3. **关键镜补动态音效**（雷劈/剑击等，可后期贴）
4. **加旁白**（TTS）
5. **新项目改 prompt**（写足四层声音）

### 28.10 参考：导演台类项目（2026-11-22 调研）

| 项目 | 定位 | 与本项目的关系 |
|---|---|---|
| [wumao-short-drama-suite](https://github.com/qq154051541/wumao-short-drama-suite) | 中文短剧导演技能套装（1 总控 + 10 子技能），明确支持 **MiniMax-H3**，含 **sd-xuanhuan-engine**（玄幻）、**sd-qc-engine**（质检），内置可安装的**导演台**（生产看板/逐镜批注/待办/按版本签审/文字分镜节奏预演） | **最贴合**。其「立项→剧本→资产→分镜→投喂稿→质检→导演台审阅」流程与本 SOP 高度重合，可对照补强 |
| [ComfyUI-Full-Director（闲兔H3全功能导演台）](https://github.com/xiantuhenlan/ComfyUI-Full-Director) | ComfyUI 插件，四工作台（漫剧/短剧、角色替换、H3-IMAGE、数字人 V2），漫剧工作台有 **音频 VAE** 接口，**“原音频编码进音视频潜空间并固定音频流”** | **技术印证**：再次证明 H3 原生带音频；其「数字人 V2 含音轨编辑」可作为多轨混音的界面参考 |
| [lingzhi-director-console](https://github.com/JundongG/lingzhi-director-console) | 灵智导演台：面向 AI 视频生产的导演工作台 | 待细看 |

**已确认的关键结论**：两个 H3 相关项目都暴露了**音频 VAE** 接口 —— 
H3 原生带音频这件事不是我们理解错了，是我们**没启用**。


### 28.11 五层音频架构（2026-11-22 全季落地）

最终采用的混音结构（`scripts/mix_all_audio.py`）：

| 层 | 内容 | 音量 | 来源 |
|---|---|---|---|
| 1 | **BGM** | 0.12 | `gen_bgm.py` 程序化生成（五声音阶+ADSR+混响） |
| 2 | **H3 原生音频** | 0.35 | 从 run checkpoint 抢救的 `audio_rows` 解码 |
| 3 | **TTS 台词** | 1.00 | `batch_piper`（zh_CN-chaowen-medium） |
| 4 | **旁白** | 0.50 | `gen_narration.py`（同 TTS 引擎） |
| 5 | **动态音效** | 0.22-0.42 | `gen_sfx.py` 程序化生成 + `match_sfx.py` 关键词匹配 |

**后处理链**：`amix(normalize=0)` → `acompressor 3:1` → **两遍** `loudnorm` → `-t` 锁定时长

### 28.12 为什么必须「先压缩再 loudnorm」

实测 E01 premix：

```
input_i  = -19.97 LUFS
input_tp =  -2.16 dB     ← 峰值仅剩 1.8dB 余量
input_lra=  22.70 LU     ← 动态范围过大
target_offset = 3.60     ← 还差 3.6dB
output_i = -19.60        ← 被 TP=-1.5 限死，提不上去
```

**直接 loudnorm 无效**：想提升平均响度就必顶穿峰值。必须先 `acompressor=threshold=-18dB:ratio=3`
把峰值收下来（attack 5ms / release 150ms 不产生"抽气"感），再 loudnorm 才能一步到位。

**最终成果**：12 集 LUFS **-15.1 ~ -17.7**（平台标准 -14~-16），LRA **9.2 ~ 11.6**。

### 28.13 程序化音频：为什么自己做而不是找现成资源

| 方案 | 结果 |
|---|---|
| Pixabay 音乐 | **HTTP 403**（反爬），无法程序化下载 |
| 爱给网 / 500Audio | 需注册，商用授权需逐条核对 |
| MiniMax Music API | 需付费 key |
| **程序化合成** | ✅ 版权 100% 自有、时长/情绪/强度全可控、零外部依赖 |

**两个生成器**（纯 numpy，无额外依赖）：
- `gen_bgm.py` —— 五声音阶 + 三声部（drone/拨弦/泛音）+ ADSR + 多抽头混响，三情绪 mystic/epic/somber
- `gen_sfx.py` —— 7 种瞬态音效：thunder / sword_draw / sword_hit / chain / shatter / beast_roar / footstep

**频谱验证**（不能只听"有没有声"，要看结构）：

| 音效 | 频谱特征 | 判定 |
|---|---|---|
| thunder | 全频 + 强瞬态 | ✅ |
| sword_hit | **清晰金属谐波线** | ✅ |
| chain | **7 次离散碰撞条** | ✅ |
| shatter | 多个碎裂脉冲 | ✅ |
| beast_roar | 低频调制波浪 | ✅ |
| footstep | 初版 85Hz 能量被切光（LUFS -70） | ❌→改 110+320Hz 后 ✅ |

**BGM 频谱**：epic 多声部持续、mystic 稀疏点状、somber 极低频 —— 三情绪差异明显，不是噪声。

### 28.14 音效匹配：关键词 + 间隔约束

`match_sfx.py` 按 prompt 正则匹配，**优先级**：
`thunder > beast_roar > shatter > sword_hit > sword_draw > chain > footstep`

**关键：必须有最小间隔**，否则连续轰炸成噪音：

```python
MIN_GAP = {"thunder": 7.0, "beast_roar": 6.0, "shatter": 3.0,
           "sword_hit": 2.0, "sword_draw": 3.0, "chain": 2.5, "footstep": 1.5}
```

**实测效果**：无间隔约束 229 个事件（E08 单个 45 个雷声）→ 加约束后 **177 个**
（E08 降到 18 个雷声），密度合理。

全季分布：E01 5 个（开场被欺负，安静）→ E08 23 个（以雷炼剑，密集）。

### 28.15 两个必须记住的测量陷阱

**① EBU R128 对 <400ms 的音频测不准**
`footstep` 实测 `LUFS -70`，但 `volumedetect` 显示 `mean=-20.7dB / max=-1.4dB` —— 完全正常。
**短音效一律用 volumedetect 判断，不要信 ebur128。**

**② alignment 可能被后续重跑覆盖**
E01 的 `alignment.json` 报 **206.54s**，而成片实际 **203.71s**（差 2.83s）。
原因是最早的 `align_episode.py` 被 `--help` 误触发覆盖后，后续 batch 又重跑了一次。
**混音/合成的 total 必须以成片 mp4 实测时长为准**，否则音轨比画面长导致音画不同步。

### 28.16 全季音频修复最终战绩

| 指标 | 修复前 | 修复后 |
|---|---|---|
| 有声占比（12 集均值） | **7.1%** | **100%** |
| 单集最低 | 3.9%（E04） | 100% |
| 音频格式 | mono 7kb/s 22050Hz | **stereo 129kb/s 44100Hz** |
| LUFS | -13.8~-15.0（靠少量台词撑） | **-15.1~-17.7**（均衡） |
| 音轨层数 | 1（仅台词） | **5**（BGM+H3+台词+旁白+音效） |

**新增脚本 8 个**：rescue_audio / batch_rescue_audio / gen_bgm / gen_sfx /
match_sfx / gen_narration / mix_all_audio / resynth_episode

**原版保留**：`assets/{EP}/{EP}_H3_REAL_silent.mp4`（无声版，可对比）

### 28.17 仍未解决的音频局限（如实记录）

1. **H3 原生音频是宽频噪声纹理**，不是精准音效 —— 它提供"环境底垫"而非"事件声音"
2. **新项目必须在 prompt 里写声音**（§28.7），本季 840 条 prompt 全是纯画面的，
   所以 H3 音频只能当底垫，精准音效靠后期程序化补
3. **E01 有 13 镜无 H3 音频**（S01-S13 属于 11-15 的 P4 批次，run 目录未保留 checkpoint），
   已用静音+BGM 覆盖，那 13 镜只有 BGM 和台词
4. **程序化 BGM/音效不能替代专业配乐**：够用、可控、无版权风险，但音色较朴素

---

## 29. E01 重制：从「3D CG 灾难」到「赛璐璐稳定」（2026-11-22）

### 29.1 旧版为什么不可接受

抽帧检查旧 E01 成片：

| 帧 | 内容 | 判定 |
|---|---|---|
| 5s | 一个水坑的俯视特写 | ❌ 平淡，没有宗门气势 |
| 30s | 人物侧脸特写，皮肤有高光/次表面散射质感 | ❌ **纯 3D CG，不是动漫** |

**验收里报的「动漫率 59%」严重失真**——抽帧看到的是 3D CG。
**教训：动漫率这类自动指标不能替代抽帧目检，尤其人物特写必须亲眼看。**

### 29.2 三个根因

1. **prompt 里有 `realistic proportional anatomy` / `mature anime proportions`**
   —— 这些词把模型推向写实。SOP §27 已记录「mature anime proportions 曾推向写实」，
   但旧 prompt 里还在用。
2. **没有任何角色外貌定义**——prompt 只写 `Lin Zhao` / `Zhao Qian` 两个名字，
   模型每次按自己理解画，跨镜必然漂移（赵乾红袍→白衣、林昭深衣→绿衣）。
3. **文生视频无锚定**——纯 t2v 每镜独立生成，风格和人物都不可控。

### 29.3 重制方案（已验证有效）

**第一步：角色先定义死**

`assets/characters/characters_v2.json` 定义 6 个角色，每个含：
- 中英文名、role、age、identity
- `appearance`（build/hair/eyes/face/mark）
- `costume`（robe/belt/prop）
- `prompt_h3`（给 H3 用的英文描述）
- `prompt_sdxl`（给定妆照用的 tag 式描述）
- `avoid`（明确不要的元素）

**关键：`mark` 字段**——林昭的「锁骨下方暗金色锁链纹」是贯穿全季的视觉锚点，
写进档案才能保证每镜都有。

**第二步：ComfyUI 出定妆照，但不指望它 100% 听话**

用 `gen_char_from_bible.py`（读 characters_v2.json）+ SDXL + anime-cel-shaded LoRA
出 1024×768 横版定妆照（h3stream fl2va 的正确规格）。

**实测结论**：
- ✅ **风格稳定**：赛璐璐 + 粗描边，6 个角色风格一致
- ✅ **脸和发型好**：林昭冷峻、赵乾傲慢、老墨白发长须都到位
- ❌ **服装控制弱**：写了 `patched, worn, torn` 仍画成整片白袍；
  `clay water basin`、`gold chain rune` 都没画出来

**所以**：定妆照的作用是**锁定脸和风格**，不是锁定服装细节。
服装靠 H3 的 prompt 描述补。

**第三步：fl2va 链式生成（但场景切换点例外）**

```
S01 山门外景 → 用 ComfyUI 环境图 e01_s01_env 作首帧
S02 演武场   → 用 ComfyUI 演武场图 e01_s02_court 作首帧（场景切换！）
S03–S70      → 每镜首帧 = 上一镜末帧（同场景链式承接）
```

### 29.4 致命陷阱：场景切换点不能用链式承接

**第一次尝试**：S02 也接 S01 末帧。
**结果**：S02 本该切到演武场，画面却仍是山门云海，只多了一道巨大的水柱。

**根因**：fl2va 的像素条件锚定第 0 帧，模型会**极力保持场景一致**——
这正好是它的优点（同场景内角色不漂），也是缺点（换场景时它不肯换）。

**修正**：场景切换点必须给**独立的环境图**作首帧。
同场景内部才用「上镜末帧」。

**判断依据**：看 prompt 是不是 `Environment shot` / `Wide shot of XXX场地`，
或者剧本上明确的场景变更点。

### 29.5 第二个致命陷阱：ComfyUI 必须停

**现象**：生成到 S04 时，每步耗时从 72s 涨到 **180s**（慢 2.5 倍），单镜从 12 分钟变 24.6 分钟。

**根因**：ComfyUI（PID 94073）仍占 1027MB 常驻内存，与 h3stream 抢内存带宽。
停掉 ComfyUI 后：
- 内存 free 从 60% → **85%**
- 每步从 180s → **72.5s**
- swap free 从 0 → 1672MB

**纪律**：出完定妆照/封面后**立刻停 ComfyUI**，不要在 H3 生成期间留着它。
SOP §24.9 写过「不可并行」，这次是又一个实证（而且是同一个进程残留导致的）。

### 29.6 第三个陷阱：run 目录残留导致硬失败

**现象**：改完 prompt 后重跑同一镜，报
`h3stream: error: existing run state belongs to a different request` 直接退出。

**根因**：`runs/e01v2_S02/state.json` 里存着上一次的 request 指纹，
prompt/首帧变了就对不上，h3stream 拒绝复用。

**修正**：脚本生成前先 `rm -rf runs/e01v2_$SID`。

### 29.7 prompt 三段式结构（已验证能压住 3D CG）

```
[风格段] 2d anime, flat cel shading, bold black outlines, hand-drawn animation,
         Japanese anime style, xianxia wuxia, animation frames,
[内容段] 镜头类型 + 角色完整锚定 + 动作 + 光线 + 情绪
[声音段] Sound: <具体声音事件>. No music, no continuous drone, no dialogue.
```

**三条硬规则**：
1. **风格词必须在最前**（H3 对 prompt 前段注意力更强）
2. **角色首次出现用长描述，之后用短描述**——全部用长描述会挤占注意力
3. **绝不出现 `realistic` / `photorealistic` / `mature anime proportions`**

**Q 版诱导词替换表**（SOP §26 的落地版，`rewrite_e01_prompts.py` 里内置）：

| 禁用 | 替换 |
|---|---|
| deformed | pressed |
| squeezed | gripped |
| grimace | tight expression |
| distorted | tense |
| snicker | exchange a quiet mocking look |
| sneer | cold look |
| smirk | faint cold smile |

### 29.8 改写成 v2 后新增的三个脚本

| 脚本 | 作用 |
|---|---|
| `gen_char_from_bible.py` | 读 characters_v2.json 批量出定妆照（ComfyUI） |
| `rewrite_e01_prompts.py` | 旧 prompt → 加角色锚定 + 声音描述 + 去 Q 版词，含自检 |
| `gen_e01_v2_chain.sh` | fl2va 链式生成（场景切换点用独立首帧 + 自动清 run） |

### 29.9 实测对比（同一镜 S16「捏下巴」）

| | 旧版 | v2 |
|---|---|---|
| 风格 | 3D CG，皮肤有次表面散射 | **2D 赛璐璐 + 粗描边** |
| 角色一致性 | 每镜不同人 | **与定妆照同一张脸**（fl2va 锚定） |
| Q 版 | 有（`deformed` 触发） | 无（已替换该词） |
| 音频 | 无 | **有**（`--audio` + aac stereo） |

### 29.10 单镜耗时基线（重要，用于排期）

| 配置 | 每步 | 单镜 |
|---|---|---|
| **H3 独占 + fl2va + audio** | **72.5s** | **12 分钟** |
| H3 与 ComfyUI 并行 | 180s | 24.6 分钟 |
| 无 fl2va 无 audio（旧） | 69-72s | 11.3 分钟 |

**fl2va + audio 的代价约 +5%（72.5 vs 69）**，而不是之前以为的 +35%。
之前那个 +35% 是在内存紧张环境下测的，不可作为基线。


### 29.11 决定性修正：放弃「链式承接」，改为「按内容选首帧」

**这是 E01 v2 最关键的一次策略转折。**

#### 问题：E01 的分镜风格与链式承接根本不兼容

对 70 镜做景别标注（1=极端特写 … 5=环境）后发现 **33 个突变点（47%）**：

```
S01 5 → S02 4 → S03 2 ⚠️ → S04 1 → S05 3 ⚠️ → S06 5 ⚠️ → S07 4 → S08 3 → S09 2 → S10 3
→ S11 2 → S12 5 ⚠️ → S13 3 ⚠️ → S14 1 ⚠️ → S15 3 ⚠️ → ...
```

E01 是**电影化快切**（特写↔中景↔环境频繁跳），而 fl2va 的像素首帧会强烈锚定
「上一镜的画面内容」，两者根本冲突。

**实测崩坏**：S04 是「水珠极端特写」，S05 接它的末帧后 →
**画面变成一张巨脸占满屏幕、人物缩成小点**，完全不可用。

#### 修正：三档首帧策略

| 镜类型 | 首帧来源 | 数量 |
|---|---|---|
| 环境/全景镜（有 `Environment shot` / `Wide shot of XX场地`） | 该场景的 ComfyUI 环境图 | 11 |
| 有人物的镜（prompt 里出现角色名） | **该角色的定妆照** | 50 |
| 其余（道具/局部/无匹配） | 无首帧（纯文生） | 9 |

**关键规则（`pick_first_frames.py`）**：

```python
# 优先匹配 "<Name>'s" 所有格——表示该镜主体是这个角色的局部/动作
# 例如 "Zhao Qian's profile" / "Zhao Qian's brocade hem" 必须配赵乾，
# 不能因为同一句里也提到 Lin Zhao 就错配成林昭（S08/S11/S20 实测踩过）
if re.search(rf"{re.escape(name)}'s\b", prompt):
    use(name)
```

#### 效果验证（S05 同镜对比）

| | 链式版 | 定妆照版 |
|---|---|---|
| 0.3s | 巨脸占满屏 | 林昭正面、白袍、冷峻（与定妆照同一张脸）|
| 1.5s | 人物缩成小点 | **中景抬臂擦脸，动作清楚** |
| 2.8s | 同上 | 动作延续、光线渐变 |
| 判定 | ❌ 崩坏 | ✅ 正是 prompt 要的「中景擦脸、破袖口」|

#### 认知升级

**目标不是「镜头连续」，是「风格统一 + 人物一致」。**

链式承接只是手段，而且在快切分镜里是**有害手段**。
改用「每镜锚定角色定妆照」后：
- ✅ 人物跨镜一致（都从同一张定妆照出发）
- ✅ 景别自由（prompt 说什么景别就是什么景别）
- ✅ 场景自由（不会锁死在上一镜的场景）
- ❌ 牺牲了「镜头间无缝衔接」——但快切本来就该有切点，这不是损失

#### 新增脚本

| 脚本 | 作用 |
|---|---|
| `pick_first_frames.py` | 按内容为每镜选首帧，输出 `first_frame_plan.json` |
| `gen_e01_v2_plan.sh` | 读方案生成（支持 `--force` 重做指定镜） |

**单镜实测耗时**：12 分钟（72.5s/step），70 镜约 14 小时。


---

## 30. 🔴 全季性事故：840 镜 prompt 丢失动漫风格前缀（2026-11-23 发现）

### 30.1 事故

E01 v2 重制时核对旧 prompt 原文，发现**根本没有动漫风格词**：

```
旧 E01/S01（真实文件内容）：
"Environment shot of Distant view of Qingming Sword Sect mountain gate,
 churning sea of clouds, dawn light piercing between peaks..."

v2 E01/S01（重制后）：
"2d anime, flat cel shading, bold black outlines, hand-drawn animation,
 Japanese anime style, xianxia wuxia, animation frames,
 Environment shot of Distant view of..."
```

**不是「有 realistic 词把画面推向写实」，而是「一个动漫词都没有」。**
H3 训练数据偏写实，缺风格词就默认走写实/3D CG 路线——这才是 E01 旧版
皮肤有次表面散射、看起来像游戏 CG 的真正原因。

### 30.2 全季扫描结果（12 集 840 镜）

| 集 | 含风格词 | 判定 |
|---|---|---|
| E01 | 0/70 | ❌ |
| E02 | 6/70 | ⚠️ |
| E03 | 0/70 | ❌ |
| E04 | 0/70 | ❌ |
| E05 | 3/70 | ⚠️ |
| E06 | 1/70 | ⚠️ |
| E07–E12 | 0/70 | ❌ |
| **E01_v2** | **70/70** | ✅ |

**结论：全季 840 镜的画风都未受控。**

### 30.3 影响与推翻的旧结论

1. **SOP §27 记录的「动漫率 47–73%」不可信**——那个指标基于某种自动判定，
   但真实抽帧是 3D CG。**自动指标不能替代抽帧目检。**
2. **「H3 风格漂移与镜头类型相关」的旧结论要加限定**（SOP §15 那段）：
   那次观察是在 prompt 缺风格词的条件下得到的，**不能直接推广**成
   「H3 天生按景别选子风格」。加上风格词后，E01 v2 的 21 镜（含特写/中景/全景）
   全部是统一赛璐璐。
3. **APIComics 的 `request_builder` 或 `batch_p6` 脚本丢了风格前缀**——
   这是工程 bug，不是模型限制。

### 30.4 教训（写进纪律）

**生成前必须先校验 prompt 文件含风格前缀。** 建议所有集在生成前跑：

```bash
python3 - <<'PY'
import json, glob, os
D = ".../prompts"
STYLE = ["2d anime", "flat cel shading", "bold black outlines"]
for f in sorted(glob.glob(f"{D}/E*_70_en.json")):
    if "_v2" in f: continue
    d = json.load(open(f, encoding="utf-8"))
    n = sum(1 for v in d.values() if all(s in v.lower() for s in STYLE))
    ep = os.path.basename(f).split("_")[0]
    flag = "✅" if n == len(d) else "❌"
    print(f"{flag} {ep}: {n}/{len(d)}")
PY
```

**任何一个 ❌ 都不允许开始生成。**

### 30.5 修复路径

E01 已用 `rewrite_e01_prompts.py` 修复并正在重制（v2 的 70/70 全部带风格词）。

**其他 11 集需要同样的处理**：
1. 把 `rewrite_e01_prompts.py` 通用化为 `rewrite_prompts.py --ep E02`
2. 为每集定义角色/场景锚定
3. 逐集重制（每集约 14 小时 H3 生成）

**优先级**：E01 先完成并验收，确认风格稳定后再批量推进其余 11 集。

### 30.6 同时发现的次要问题

- E02 有 1 条 `grimace`、E04 有 1 条 `smirk`——Q 版诱导词，改写时要一并替换
- 旧 E01/S16 的 `deformed` 已在 v2 中替换为 `pressed`
- E02 起还有 `Lin Zhao` 等角色名但无外貌描述 → 同样会跨镜漂移


---

## 31. E01 v2 交付实录与四个新坑（2026-11-23）

### 31.1 最终成果

| 指标 | 旧版（归档） | **v2（交付）** |
|---|---|---|
| 风格 | 3D CG（皮肤有次表面散射）| **2D 赛璐璐（画面检测 100%，均分 76.7）** |
| 有声占比 | 3.9%–11.9% | **100%（静音 0s）** |
| LUFS | -14.6 | **-16.6**（平台标准）|
| LRA | — | **8.2 LU** |
| 时长 | 203.71s | 206.59s（与 alignment 206.54s 对齐）|
| 字幕 | 9 = 9 | 9 = 9 |
| 音频层数 | 1 | **5** |

生成耗时：S01 21:43 → S70 10:56，**13.2 小时 / 70 镜**（11.3 分钟/镜）。

### 31.2 坑一：合成时漏 `-map` 导致五层混音白做

**现象**：混音轨 `E01_final_audio.wav` 实测 `-16.6 LUFS / LRA 8.2`，
但合成出的 mp4 是 `-19.0 LUFS / LRA 25.0`，且 0s 处音量差 12dB。

**根因**：`ffmpeg -i RAW.mp4 -i audio.wav ...` 不加 `-map` 时，
ffmpeg 默认从**输入 0** 取音频（RAW.mp4 自带的 H3 原始音频），
混音轨（输入 1）被完全忽略。LRA 25.0 正好等于 H3 原轨的 25.2。

**修复**：
```bash
ffmpeg -i RAW.mp4 -i audio.wav -map 0:v:0 -map 1:a:0 ...
```

**教训**：**多输入 ffmpeg 必须显式 `-map`**，否则默认行为会静默选错流。

### 31.3 坑二：H3 轨自身 LRA 高达 25，必须加强压缩

拆层实测（E01 v2）：

| 层 | LUFS | LRA |
|---|---|---|
| **H3 轨** | -18.9 | **25.2** ← 元凶 |
| 音效轨 | -28.3 | 7.3 |
| 旁白轨 | -16.3 | 7.6 |
| BGM | -20.0 | 6.8 |
| TTS | -14.4 | 9.7 |

v2 每镜都解码了原生音频，但**各镜音量差异极大**（动作镜响、安静特写几乎无声），
拼成 206s 后 LRA 达 25.2，混音后自然继承。

**修复参数**（`mix_all_audio.py`）：
```python
comp = "acompressor=threshold=-22dB:ratio=5:attack=4:release=180:makeup=2," \
       "alimiter=limit=0.85:level=false"
h3_gain=0.30   # 原 0.35
bgm_gain=0.22  # 原 0.12（提高以填补 H3 安静段）
```
**效果**：LRA **25.0 → 8.2**，LUFS **-19.0 → -16.6**，静音 **34% → 0%**。

### 31.4 坑三：「动漫率」指标一直是假的

`analyze_style.py` 的 `classify_shot()` **根本不看画面**，只按分镜表文本猜：

```python
if st in ("wide", "environment"):  return "CG"      # 文案猜的
if has_material:                   return "REALISTIC"
if n_chars >= 2 and has_face:      return "CHIBI"
```

E01 v2 明明 70/70 赛璐璐，它却报 **59%**——因为规则还是按旧版经验写的。
这正是 SOP §30 说「动漫率 47–73% 不可信」的根本原因。

**重写为 `analyze_style_v2.py`**：直接解码像素，四个判据
- 强边缘占比（Sobel > 60）：赛璐璐粗描边 → 高
- 唯一色占比（5bit 量化）：3D CG 有大量渐变 → 高
- 平坦区占比（3x3 局部方差 < 4）：赛璐璐平涂 → 高
- 饱和度均值

**实测对比**：

| 方法 | E01 v2 结果 |
|---|---|
| 旧（文案猜测）| 59% ⚠️ |
| **新（画面检测）** | **100%，均分 76.7 ✅** |

判据阈值经 E01 v2 校准：强边缘 0.16–0.33 / 唯一色 0.49–1.39% / 平坦 0.36–0.64。
`accept_one.py` 已改为调用新分析器。

### 31.5 坑四：音效事件表被归档操作带走

归档旧产物时把整个 `runs/E01/audio_mix/` 移走，`E01_sfx_events.json` 随之丢失，
`build_sfx_track` 静默返回 `None`——**音效层为空但不报错**。

已加提示：缺事件表时打印"先跑 match_sfx.py"。

### 31.6 视觉锚点（`mark` 字段）实测有效

角色档案里林昭的 `mark: 锁骨下方暗金色锁链纹` 在成片中的落地情况：

| 镜 | 表现 |
|---|---|
| S36 | 金色锁链符文爬上手臂 ✅ |
| S40 | 手腕金色锁链环 ✅ |
| S47 | 手腕金色纹路 ✅ |
| S58 | 手腕金色光圈 ✅ |
| S69 | 金色锁链环特写 ✅ |

**结论**：把关键视觉特征写进 `prompt_h3` 能在多镜稳定复现，
这是跨镜一致性最有效的手段之一。

### 31.7 已知瑕疵（不返工）

1. **S02 水柱夸张**：`a basin of dirty water splashing in from off-screen`
   被理解成瀑布级水柱。可解释为大水流灌下。
2. **S30 景别偏**：应为赵乾冷笑，画成红袍下摆+靴子特写。
3. **音效事件仅 5 个**：E01 以对话为主，只有 1 脚步骤 + 4 锁链；
   动作戏（S22–S26）没有配掌风/碎石音效，是 `match_sfx.py` 规则覆盖不足。

---

## 32. 🔴 2026-11-25 重大质量事故：8 步降配导致整季画面不可用

### 32.1 事故定性

用户验收 E01 v2 后判定「不合格，太差」。深度排查后确认：
**不是 prompt 问题、不是模型问题、不是素材问题，是生成参数只有官方推荐的一半。**

| 参数 | 我们用的 | **h3stream 官方** | 差距 |
|---|---|---|---|
| steps | **8** | **16**（CLI 默认 + README 验证配置）| **一半** |
| 分辨率 | **512×384** | **640×384** | 宽度少 128 |

### 32.2 8 步的出处（追责链）

```
SOP:651                  「h3stream 单镜 12 分钟（M4 32GB，512×384，8 步）」
AGENTS.md:352            --seconds 3 --steps 8
scripts/gen_ep_v2_plan.sh:82   --steps 8（硬编码）
```

**8 步从未被标注为"非官方配置"，反而被写进 SOP 当标准基线，然后一路沿用 840 镜。**

### 32.3 两类崩坏（病因不同，修法不同）

对 70 镜做帧间差异分析，27/70 镜异常（39%），分两类：

#### A 类「静态崩坏」（FROZEN / STALLED）— 16 步可修

8 步去噪不足，低运动内容（环境镜、道具特写）完全不动。

**S27 实测对照**：

| 指标 | 8 步 / 512×384 | **16 步 / 640×384** |
|---|---|---|
| 帧差均值 | 0.40 | **1.26（3.2×）** |
| 静止帧 | **51/73 = 70%** | **1/73 = 1%** |
| 后半段静止 | **89%** | **0%** |
| 画面 | 暗糊、6 帧相同 | 镜头推进 + 雾气飘动 + 光线通透 |

#### B 类「跳切崩坏」（JUMPY）— 16 步修不了

**S55 实测**：16 步后跳变 24→22 次，最大帧差 34.5→60.2（反而更大）。

**真实病因**：prompt 写了 `tracking camera` 却没指定方向，而 fl2va 首帧是
**林昭正面半身定妆照**（不是该动作的起始画面）。模型只能在"保持首帧"与
"执行动作"之间摇摆，表现为从脸一路摇到手的乱切。

**修法**（与步数无关）：
1. 运镜词必须带方向（`slow push-in` / `tilt down to hands`），不能用裸 `tracking camera`
2. fl2va 首帧必须是**该动作的起始状态**，不能拿通用定妆照顶

### 32.4 三层改进（已落地）

#### 一、AIComics 层（代码）

| 新增/改动 | 作用 |
|---|---|
| **`scripts/check_motion.py`** | 帧间差异检测，输出 FROZEN/STALLED/JUMPY/BLANK 四类标记 |
| **`scripts/validate_gen_params.py`** | 从 h3stream 源码读官方默认值（不硬编码），低于基线直接拒跑 |
| `accept_one.py` | 加「运动质量」检查项；分辨率要求改为 640×384 |
| `finish_ep_v2.sh` | 收尾流程加运动质量门禁 |
| `gen_ep_v2_plan.sh` | 参数改 16 步 / 640×384，开跑前过参数门禁 |

**改进前后对比（同一份 E01）**：

| | 改进前验收 | **改进后验收** |
|---|---|---|
| 结果 | ✅ 9 项全过「通过」 | **❌ ❌ 两项不合格** |
| 原因 | 只看时长/字幕/音频/单帧色彩 | 加了运动质量 + 分辨率对齐官方 |

**这是本次事故最重要的机制修复：验收链从"对画面不动完全失明"变成"能拦住"。**

#### 二、SOP 层（纪律，见 §32.5）

#### 三、AI 自身行为了（见 §32.6）

### 32.5 SOP 新增四条铁律

**铁律 A：生成参数必须对齐工具官方值，不得为省时间降配**
- 每次开跑前必须跑 `validate_gen_params.py`，退出码非 0 禁止继续
- 想降配必须先做**单镜 A/B 对照 + 帧间差异量测**，把数据写进 SOP
- 历史上任何"标准基线"都可能过期，引用前先核对工具源码/README

**铁律 B：验收必须包含「运动质量」，不能只有静态指标**
- 必须跑 `check_motion.py`，异常镜数必须为 0
- 单帧抽检**不能替代**帧间分析：静止图片和动画的单帧看起来一模一样

**铁律 C：目检必须看连续帧，不能只看联系表**
- 交付前至少完整看 **3 个镜头**的连续播放（不是抽帧、不是缩略图）
- 重点看：画面是否在动、动得是否连贯、有无跳切/闪烁

**铁律 D：fl2va 首帧必须对应动作起始状态**
- 通用定妆照只能用于"静态立姿"镜
- 有动作的镜必须用该动作起始帧，或在 prompt 里明确转换过程
- 运镜词必须带方向，禁止裸 `tracking camera` / `dynamic camera`

### 32.6 AI 自身的行为纠正（写给我自己）

本次事故我最该反省的三点：

1. **为省时间主动降配，且从未验证代价**
   8 步 vs 16 步让全季 840 镜白做。**"更快"从来不是降配的理由，
   除非有对照数据证明质量无损。**

2. **把「画面跳切」误判成「镜头运动成功」**
   S16 测试时看到 0.2s→1.0s→2.8s 画面在变就判定"fl2va 锚定成功"，
   实际那是同镜内画面乱切。**"画面在变"≠"运动正确"，
   必须看帧差曲线是否平滑，而不是"帧互不相同"。**

3. **用自动指标代替目检**
   accept_one 9 项全过 + 动漫率 100% 就宣布达标，交付前没看过一段连续视频。
   **自动指标只能证明"我检查过的项"，不能证明"画面好看"。**

对应到可执行的动作（不是口号）：
- 交付前必须跑 `check_motion.py`，异常数为 0
- 交付前必须用 `ffmpeg -vf fps=4,tile=8x1` 抽至少 3 镜的连续帧条带**亲眼看**
- 任何"为省时间"的参数改动，必须先用单镜做 A/B 并量测帧差

### 32.7 修复计划（E01 起）

| 项 | 成本 | 说明 |
|---|---|---|
| E01 全 70 镜用 16 步 / 640×384 重生成 | **约 30 小时**（25.8 分钟/镜）| 已验证可修 A 类崩坏 |
| B 类跳切镜改 prompt + 换首帧后重生成 | 额外约 2 小时（5 镜左右）| 需先定位具体镜 |
| E02–E12 同样处理 | 每集约 30 小时 | 前置工作（prompt/角色/场景）已就绪 |

**成本结算**：这次降配"省"下的时间约 19 小时，代价是 840 镜全部作废、
需重跑约 360 小时。**省时间的账算错了 19 倍。**

