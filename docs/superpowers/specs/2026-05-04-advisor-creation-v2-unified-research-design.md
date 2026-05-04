# 顾问创建 V2：统一增强 Research 框架设计

## 背景

当前 H5 版顾问创建链路已经具备完整闭环：

- `intake`
- `advisor_build`
- `research_extract`
- `research_synthesize`
- `profile_generate`
- `synthesize_skill`
- `validate`
- `publish`

它已经满足“可创建、可预览、可发布、可用于聊天和路由”的产品要求，但与仓库根目录的 [skill.md](/Volumes/Code/github_project/nuwa-skill/skill.md) 相比，仍存在明显差异：

- 创建逻辑更偏产品闭环，而不是深度蒸馏方法论
- 研究过程可解释性不足
- 对一手资料的优先级还不够强
- `SKILL.md` 的人物感、思维框架深度、表达 DNA 还不够稳定
- 质量验证仍以结构完整性为主，对“像不像这个顾问”的检验较弱

根目录 `skill.md` 的价值不在于其目录组织，而在于其方法论：

- 本地一手语料优先
- 按人格/方法论维度拆分 research
- 中间有调研与提炼检查点
- 不只检查结构，还检查“人格一致性”

本设计的目标，是把这些高价值部分产品化，接入现有 runtime，而不是推翻当前 H5 主链路。

## 用户已确认的关键决策

本设计基于以下已确认选择：

- 范围：人物顾问与方向顾问共用一套增强 research 框架
- 交互：默认全自动，但在 build detail 中半透明展示“调研摘要 / 提炼摘要”
- 输入：支持链接、文本粘贴、文件上传
- research：采用真实多 agent 并行执行
- 编排：统一框架，不同模板；人物顾问与方向顾问共用 6 维 slots，但执行映射不同
- 产物：对外接口保持兼容，增强 `SKILL.md` 内部结构和内容质量

## 目标

1. 在不破坏现有 `/advisors/new -> /advisor-builds/<id> -> publish` 主链路的前提下，增强顾问创建质量。
2. 建立统一的增强 research 框架，同时支持人物顾问与方向顾问。
3. 让本地一手资料成为 research 的最高优先级输入。
4. 让 build detail 可展示“调研摘要”和“提炼摘要”，提升过程透明度。
5. 保持现有 `profile.json`、`SKILL.md`、`research-* artifacts` 对外兼容。
6. 将质量验收从“结构合法”提升到“结构合法 + 内容干净 + 风格/边界更一致”。

## 非目标

1. 不重做首页咨询、单聊、多顾问咨询主链路。
2. 不重构 persona router、chat API、history 语义。
3. 不把创建流程改成重交互、多轮人工确认流程。
4. 不在 V2 中直接引入音视频上传转写。
5. 不在 V2 中把现有 `profile.json` 和前端展示协议整体推翻。
6. 不要求每个 build 都必须完整跑满所有 research 维度才能生成。

## 设计概览

V2 采用“两层架构”：

### 1. 创建编排层

继续沿用现有产品闭环与任务运行时：

- `advisor_create_intake`
- `advisor_builds`
- `agent_runtime`
- `publish`
- `persona lifecycle`

这一层负责：

- 创建入口
- build job 生命周期
- 事件流
- artifact 落盘
- 发布与缓存刷新

### 2. 增强 research 层

这是 V2 的新增核心能力，负责：

- 本地语料接入
- 多 agent 并行 research
- 6 维 research slots
- research 汇总
- distillation 提炼
- `profile.json` 增强生成
- `SKILL.md` 增强生成
- 质量验收增强

产品上仍然是一条创建链路，内部则升级为可扩展、可解释、可降级的统一 research 框架。

## 主链路设计

V2 推荐将现有 build workflow 扩展为：

1. `intake`
2. `source_ingest`
3. `advisor_classify`
4. `research_plan`
5. `parallel_research`
6. `research_summarize`
7. `distill`
8. `profile_generate`
9. `synthesize_skill`
10. `validate`

说明：

- `source_ingest` 负责把链接、粘贴文本、上传文件规范化为统一 source manifest
- `parallel_research` 负责按 slot 并发调度 research agents
- `research_summarize` 负责生成 build detail 可读的研究摘要
- `distill` 负责提炼心智模型、表达 DNA、决策启发式、边界等中间结果
- `profile_generate` 与 `synthesize_skill` 保留现有职责，但输入变为更高质量的 research / distillation 结果

## 统一的 6 维 Research Slots

V2 底层统一定义 6 个 slots：

- `writings`
- `conversations`
- `expression_dna`
- `external_views`
- `decisions`
- `timeline`

这样做的原因：

- 人物顾问与方向顾问共享统一的 research 语言
- build detail 能稳定展示“缺了哪一维”
- prompt 可以稳定消费同类输入
- 后续接入更强 runtime 或外部 agent 时边界清晰

## 人物顾问的 Slot 映射

人物顾问尽量跑满 6 维：

- `writings`
  - 书、长文、博客、演讲稿、系统表达
- `conversations`
  - 访谈、播客、AMA、深度对谈
- `expression_dna`
  - 高频用词、口头禅、类比方式、语气、幽默方式
- `external_views`
  - 传记、批评、同行观察、外部评价
- `decisions`
  - 重大决策、转折点、公开行动案例
- `timeline`
  - 人物关键节点、思想转变、近年动态

人物顾问最终重点输出：

- 核心心智模型
- 决策启发式
- 表达 DNA
- 价值观与反模式
- 智识谱系
- 诚实边界

## 方向顾问的 Slot 映射

方向顾问不强行拟人化，但仍使用同一套 6 维 slots，只做语义映射：

- `writings`
  - 经典框架、官方文档、领域方法论文档
- `conversations`
  - 高质量问答、案例讲解、访谈式说明
- `expression_dna`
  - 这个方向最适合采用的解释风格和顾问语气
- `external_views`
  - 争议流派、批评意见、常见误区
- `decisions`
  - 典型决策案例、失败模式、执行分岔点
- `timeline`
  - 该领域近年的演变、主流做法变化、阶段性趋势

方向顾问最终重点输出：

- 方法论框架
- 常见误区
- 决策分岔点
- 适用边界
- 任务型 Agentic Protocol

## 多 Agent 并行执行设计

### Orchestrator

`parallel_research` 阶段新增一个 orchestrator，职责是：

1. 读取 `advisor_type`
2. 生成 `slot_plan`
3. 为每个启用 slot 生成独立任务
4. 并行调度对应 research agent
5. 等待结果或超时
6. 汇总 `slot_results`

### 执行规则

- 人物顾问：默认 `6/6` 全开
- 方向顾问：默认 `4-6` 启用，依映射模板决定强/弱执行
- 单个 slot 对应一个 research agent
- 一个 slot 的结果不依赖另一个 slot 成功后才启动

### 降级策略

#### slot 级降级

- 某个 research agent 超时、返回空结果、源不足
- 不终止整单
- 标记该 slot 为 `missing`、`weak` 或 `degraded`

#### source 级降级

- 公网 research 失败时，优先退回：
  - 上传文件
  - 用户粘贴文本
  - 用户参考链接
  - 本地 heuristic

#### build 级降级

- 只要核心 slots 足够支撑生成，就继续构建
- 最终把缺口写入 `qualityWarnings`
- build detail 事件流展示具体降级原因

### 失败原则

V2 把多 agent research 定位为“增强层”，不是“阻断层”：

- 研究尽量做满
- 但不允许因为某一维失败就让整单不可用
- 宁可诚实降级，也不生成看似完整但事实单薄的顾问

## 本地语料接入设计

### 用户输入形式

创建页统一提供“补充资料”区，支持：

- `reference_urls`
- `source_texts`
- `uploaded_files`

支持的上传类型：

- `pdf`
- `md`
- `txt`
- `srt`
- `vtt`
- `docx`

### Source Priority

Research 层的 source 优先级为：

1. 用户上传文件
2. 用户粘贴文本
3. 用户提供链接
4. Tavily / SearXNG / DuckDuckGo
5. heuristic fallback

规则：

- 某 slot 先消费最高优先级 source
- 若信息仍不足，再继续补公网 source
- 不允许在已有高质量一手资料时，反而优先用低质量网页摘要覆盖

### Source Ingest

新增 `source_ingest` 阶段，职责：

- 标准化文件与文本来源
- 提取基础元信息
- 写入统一 source manifest
- 为 planner 提供“已有哪些一手资料”的上下文

## Artifact 设计

### 保留现有主工件

- `research-plan.json`
- `research-sources.json`
- `research-extractions.json`
- `research-signals.json`
- `research-score.json`
- `research-summary.md`
- `profile.json`
- `SKILL.md`

### V2 新增工件

- `source-manifest.json`
  - 记录 build 收到的链接、文本、上传文件及优先级
- `slot-plan.json`
  - 记录 6 个 slots 的启用情况、目标、优先来源
- `slot-results/<slot>.json`
  - 每个 slot 的结构化 research 输出
- `slot-summary.json`
  - build detail 用的研究摘要聚合
- `distillation-summary.json`
  - build detail 用的提炼摘要聚合

### 设计原则

- 新增工件用于增强 explainability
- 不替代现有主工件
- 让老逻辑仍能读旧字段，前端渐进升级

## API 与 Schema 兼容策略

### 保留现有接口

- `POST /api/advisor-builds`
- `GET /api/advisor-builds/{job_id}`
- `GET /api/advisor-builds/{job_id}/events`
- `POST /api/advisor-builds/{job_id}/publish`

### 推荐新增接口

- `POST /api/advisor-sources/upload`

返回：

- `source_ids`
- `manifest entries`

创建 build 时再把 `source_ids` 带入 `POST /api/advisor-builds`。

原因：

- 避免让 `POST /api/advisor-builds` 直接承载大型 multipart 流量
- 便于失败重试
- 便于后续“补资料后重建”
- 便于后续做 source 删除、替换、复用

### Build Create Request 扩展

在现有字段基础上新增：

- `source_ids`
- `source_texts`

兼容原则：

- 老调用方不传新字段仍可工作
- 新前端逐步接入上传和粘贴文本

### Build Status Response 扩展

在现有 `AdvisorBuildStatus` 基础上新增：

- `slot_summary`
- `distillation_summary`

兼容原则：

- 旧前端忽略这些字段也不受影响
- 新版 build detail 按需读取展示

## Build Detail 的半透明展示

build detail 新增两个可查看区块：

### 1. 调研摘要

按 slot 展示：

- slot 名称
- 启用状态
- 来源数
- 质量等级
- 关键发现
- 是否缺失 / degraded

### 2. 提炼摘要

按最终提炼结果展示：

- 核心心智模型
- 决策启发式
- 表达风格
- 适用边界 / 不适合边界

不展示 slot 的原始长文或原始 extraction 噪音，避免页面过重。

## `SKILL.md` 生成增强

### 兼容原则

- 不推翻现有模板骨架
- 保持现有章节名与 validator 约束兼容

### 人物顾问增强重点

- 核心心智模型
- 决策启发式
- 表达 DNA
- 价值观与反模式
- 智识谱系
- 更强的 Agentic Protocol

### 方向顾问增强重点

- 方法论框架
- 常见误区
- 决策分岔点
- 适用边界
- 更任务型的 Agentic Protocol

### Agentic Protocol

Protocol 由 distillation 结果驱动，而不是固定模板硬写：

- 人物顾问：
  - 更强调“这个人会先研究什么，再怎么判断”
- 方向顾问：
  - 更强调“这个方法论下应先看哪些约束、事实和执行条件”

## `profile.json` 生成增强

`profile.json` 仍然是路由与前端消费层，不做结构性重构，但生成逻辑升级为更多依赖 distillation 结果：

- `routerSummary`
  - 吃 distillation summary，而不是只吃 research summary
- `bestFor`
  - 只保留短场景 / 短标签
- `notBestFor`
  - 只保留能力边界，不混入建议句
- `routingKeywords`
  - 优先来自模型关键词、领域标签、稳定场景
- `conversationStarters`
  - 优先来自提炼后的自然问题模板
- `qualityWarnings`
  - 同时吸收 slot 缺失、source 弱、人格还原风险

## 质量验收升级

V2 采用三层验收：

### 第一层：结构与脏内容验收

继续使用现有：

- `sanitize_skill_markdown`
- `validator`
- `qualityWarnings`

确保：

- 没有抓取残留
- 没有多主体混杂
- 没有长摘录式开场
- 结构完整

### 第二层：research 完整度验收

新增 slot 质量判断：

- 开启了哪些 slot
- 每个 slot 的来源数量
- 是否有高优先级本地资料
- 是否存在关键 slot 缺失
- 是否过度依赖低质量公网摘要

### 第三层：一致性轻验收

先做轻量版，不阻断 build，但进入 warning / score：

- `stance check`
  - 回答方向是否符合提炼出的核心判断
- `voice check`
  - 表达风格是否稳定
- `boundary check`
  - 不适合问题是否诚实收口

## Darwin Lite 的角色调整

Darwin Lite 在 V2 中保留，但定位调整为“最后一公里增强器”：

- 不负责补主要研究缺口
- 不负责从零造出人物感
- 只在 research / distillation 已具备基础后，做定向润色和结构增强

这样可以减少“Darwin Lite 负责救火”的不稳定局面。

## 实施顺序

推荐分四阶段推进：

### 阶段 1：数据与流程底座

- 新增 `source_ingest`
- 新增 `source-manifest.json`
- 新增 source upload / source ids 流程
- build detail status schema 预留 `slot_summary` / `distillation_summary`

### 阶段 2：多 Agent Research 框架

- 定义 6 维 slots
- 实现人物 / 方向的 slot 映射模板
- 实现 orchestrator
- 实现 `slot-results` / `slot-summary`
- 实现 slot 级 / source 级 / build 级降级

### 阶段 3：提炼与生成增强

- 新增 `distillation-summary.json`
- 提升 `profile_generate` 输入质量
- 提升 `SKILL.md` prompt
- 动态生成 Agentic Protocol

### 阶段 4：验收与 UI 展示

- 增加 research 完整度判断
- 增加一致性轻验收
- build detail 展示调研摘要 / 提炼摘要
- 整合 warnings、events、darwin score

## 风险与缓解

### 风险 1：真实多 agent 增加复杂度和失败率

缓解：

- 设计为增强层，不是阻断层
- 必须有 slot 级降级
- 保持 build 可以在部分 slot 缺失时继续完成

### 风险 2：创建时长变长

缓解：

- 人物与方向使用不同 slot 强度模板
- 对弱相关 slot 使用轻执行或快速降级
- build detail 及时显示进度和已完成项

### 风险 3：前端与 API 兼容成本上升

缓解：

- 不删除旧字段
- 只新增扩展字段
- 旧页面不读新字段也能正常工作

### 风险 4：本地上传资料使存储与清理复杂化

缓解：

- source upload 独立接口
- manifest 统一管理
- build artifact 与 uploaded source 分层
- 后续可补 source 生命周期清理策略

## 成功标准

完成 V2 后，应达到：

1. 用户仍能通过一句话快速创建顾问。
2. 人物顾问与方向顾问共享同一套增强 research 框架。
3. 本地资料会被优先纳入 research，而不是只作为备注存在。
4. build detail 可展示“调研摘要 / 提炼摘要”。
5. `SKILL.md` 比当前版本更像根目录 `skill.md` 的深度蒸馏产物。
6. `profile.json` 保持兼容，但文案和边界字段更干净。
7. 某个 research agent 失败不会直接让整单不可用。

## 推荐结论

推荐按本设计推进。

原因：

- 它保留了现有 H5 产品主链路的稳定性
- 充分吸收了根目录 `skill.md` 的高价值方法论
- 通过统一 slots 和半透明 build detail，让后续迭代更可解释
- 对未来接入更强 agent runtime 或更复杂 skill workflow 也更友好

这是一条“先增强底座，再提升质量，而不是推翻重做”的可实施路径。
