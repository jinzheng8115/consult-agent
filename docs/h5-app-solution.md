# ai-consult agent H5 网页 App 方案设计

## 1. 文档目标

本文档回答两个问题：

1. 当前 `ai-consult agent` 项目的核心能力是什么
2. 如何把这些能力产品化为一个可上线的 H5 网页 App

目标不是把仓库机械搬到网页里，而是把它从“Claude Code 里的 Skill 工作流”升级为“普通用户可直接使用的 Web 产品”。

> 2026-05-02 状态说明：本文最初是 H5 产品化方案设计文档。当前仓库已经落地 ai-consult agent：`apps/web` 提供 H5 前端，`apps/api` 提供 FastAPI 后端，支持首页语义顾问匹配、单顾问聊天、多顾问咨询、顾问发现、历史会话、H5 创建顾问、内部轻量 Agent Runtime，以及 DeepSeek/OpenAI-compatible LLM 配置。实际启动与验收以 [V1 Runbook](v1-runbook.md) 为准，当前一键启动命令是 `pnpm dev`。

---

## 2. 对现有项目的理解

### 2.1 项目本质

`nuwa-skill` 不是传统 SaaS，也不是现成的聊天网站，而是一个“元技能”：

- 输入一个人物、主题，或一个模糊需求
- 自动完成资料采集、调研整理、思维框架提炼、质量验证
- 输出一个可运行的 `SKILL.md`
- 后续可以用这个人物/主题的认知框架继续对话

它本质上是一套“人物认知蒸馏引擎”。

### 2.2 当前项目已经具备的能力

仓库里的能力可以抽象成 6 个模块：

1. `需求分流`
   - 识别用户是在指定人物，还是只表达了模糊需求
   - 模糊需求时，会先推荐候选人物或主题

2. `多源调研`
   - 以 6 个维度组织资料：
   - 著作
   - 对话
   - 表达 DNA
   - 外部评价
   - 关键决策
   - 时间线

3. `结构化提炼`
   - 从调研资料里提炼：
   - 3-7 个核心心智模型
   - 5-10 条决策启发式
   - 表达风格
   - 价值观、反模式、诚实边界

4. `Skill 构建`
   - 把提炼结果填入标准模板，生成最终 `SKILL.md`

5. `质量验证`
   - 对生成结果做规则校验与示例问题测试

6. `辅助脚本`
   - 字幕清洗
   - 调研摘要合并
   - Skill 质量检查

### 2.3 产品化仍需补齐的能力

如果要从当前 V1.1 继续推进到完整 H5 产品，还需要补齐：

- 用户系统
- 文件上传与资料管理
- 顾问任务列表、草稿删除、版本管理和权限控制
- 商业化能力

所以，H5 版本不是简单“套个壳”，而是一条从顾问对话到顾问蒸馏工作台的产品化路线。

> V1.1 已更新：用户系统、上传资料、商业化能力和完整运营后台仍未落地；但 Web 前端、后端 API、基础会话历史、语义顾问路由、单聊、多顾问咨询、创建顾问任务、极简创建入口、进度展示、生成预览、质量提示和发布闭环已经在 `apps/web` 与 `apps/api` 中实现。

---

## 3. H5 产品定义

### 3.1 产品定位

建议把 H5 版定义为：

> 一个可以让用户直接调用“顶级人物/主题顾问”进行深度对话，并支持用户自定义蒸馏顾问的移动端 Web App。

### 3.2 产品价值

它解决的不是“陪聊”，而是“借脑”：

- 用户不用只问 AI
- 用户是借某个认知框架来思考问题
- 回答重点不是模仿名言，而是输出带人格和方法论的分析

### 3.3 核心产品形态

建议拆成两个产品层：

#### 层 A：顾问对话 App

面向普通用户，直接使用现成顾问：

- 用乔布斯视角看产品
- 用芒格视角看投资
- 用费曼视角解释复杂概念
- 用 Naval 视角看人生策略

#### 层 B：蒸馏工作台

面向进阶用户或创作者：

- 自己指定一个人物/主题
- 上传资料或补充链接
- 生成专属顾问

### 3.4 推荐的产品路线

不要第一版同时做两层。

建议顺序：

1. 先做“顾问对话 App”
2. 再做“蒸馏工作台”

原因：

- 现有 examples 已经能支持第一版内容供给
- 可以先验证用户是否真的愿意为“人物视角聊天”买单
- 避免第一期就进入重型资料处理和长任务编排

---

## 4. 目标用户

### 4.1 第一类用户：高认知内容消费者

特征：

- 对产品、商业、投资、成长有持续兴趣
- 希望获得有风格、有判断的建议，而不是通用回答

需求：

- 遇到问题时，快速切换一个可信的“思考镜头”

### 4.2 第二类用户：创作者和创业者

特征：

- 经常需要战略判断、内容策划、表达优化
- 愿意长期使用特定顾问

需求：

- 希望形成自己的“顾问团”
- 同一问题得到多角色观点碰撞

### 4.3 第三类用户：高级用户

特征：

- 想蒸馏某个行业人物、方法论或团队知识

需求：

- 想把公开资料或私有资料转化为专属顾问

---

## 5. MVP 功能范围

### 5.1 当前 V1.1 已完成

1. 首页发现页
2. 顾问详情页
3. 单顾问聊天
4. 多顾问咨询
5. 会话历史
6. 顾问发现与分类浏览
7. 首页最近会话与继续对话
8. H5 创建顾问入口、任务进度、生成预览、质量提示和发布
9. 创建顾问增强画像字段：`categories`、`bestFor`、`notBestFor`、`routingKeywords`、`conversationStarters`、`qualityWarnings`
10. DeepSeek / OpenAI-compatible / Anthropic / stub LLM 配置

### 5.2 当前仍不做

1. 用户登录和账号体系
2. 上传 PDF / 视频 / 字幕
3. 顾问 marketplace
4. 团队协作
5. 任务列表、草稿删除、版本管理、权限审批
6. 在线高级编辑 `SKILL.md`

### 5.3 下一阶段建议

1. 顾问创建任务列表与草稿管理
2. 上传资料
3. 调研过程可视化
4. 生成后编辑和再训练
5. 登录、收藏同步和跨设备会话

---

## 6. H5 页面结构

### 6.1 页面地图

```mermaid
flowchart TD
  A[首页 Discover] --> B[顾问详情 Advisor]
  A --> C[聊天 Chat]
  A --> D[多顾问咨询]
  A --> E[我的 My]
  E --> F[历史会话]
  E --> G[收藏顾问]
  E --> H[创建顾问入口 第二阶段]
  H --> I[上传资料]
  I --> J[蒸馏任务进度]
  J --> K[生成的顾问详情]
```

### 6.2 首页 Discover

目标：

- 让用户快速理解“这不是普通 AI”
- 让用户 10 秒内发起第一次聊天

建议模块：

- 顶部品牌区
- 热门顾问卡片
- 按领域分类
- 示例问题
- 多顾问咨询入口
- 最近使用

### 6.3 顾问详情页

展示内容：

- 顾问头像和简介
- 擅长领域
- 代表性心智模型
- 回答风格标签
- 示例问题
- 开始对话按钮

### 6.4 单顾问聊天页

核心能力：

- 按角色风格生成回答
- 支持追问
- 支持“换一个顾问看”
- 支持“需要实时信息时先检索再分析”

建议模块：

- 角色头部信息
- 消息流
- 推荐问题 chips
- 回答工具栏
  - 追问
  - 收藏
  - 分享
  - 切换顾问

### 6.5 多顾问咨询页

这是产品差异化很强的功能。

用户输入一个问题，同时得到 2-4 个顾问回答，并可以继续向全部顾问追问，或选择其中一位进入单聊。

适合场景：

- 产品决策
- 内容选题
- 投资判断
- 人生选择

展示方式：

- 上方统一问题
- 下方多列回答卡片
- 支持“继续追问全部”
- 支持“把其中一个拉进单聊”

### 6.6 第二阶段：创建顾问页

流程建议分 4 步：

1. 输入人物或主题
2. 选择用途
3. 上传资料 / 补充链接
4. 提交蒸馏任务

---

## 7. 系统架构设计

### 7.1 总体架构

```mermaid
flowchart TB
  U[H5 Client] --> G[API Gateway / BFF]
  G --> C[Chat Service]
  G --> P[Persona Service]
  G --> J[Job Service]
  G --> A[Auth Service]
  J --> D[Distill Orchestrator]
  D --> I[Ingestion Service]
  D --> R[Research Service]
  D --> S[Synthesis Service]
  D --> Q[Quality Check Service]
  C --> X[LLM Runtime]
  C --> V[Retrieval Layer]
  P --> PG[(PostgreSQL)]
  J --> RE[(Redis Queue)]
  I --> OS[(Object Storage)]
  V --> VC[(Vector Index)]
  R --> OS
  S --> PG
  Q --> PG
```

### 7.1.1 LLM Runtime 不是隐含能力，而是独立模块

H5 里一旦进入“调用顾问 skill”或“多顾问咨询”，就一定会发生 LLM 调用。

这件事不能只理解成“把 `SKILL.md` 当成一段 prompt 发给模型”，因为真实运行时还要处理：

- 不同 skill 的上下文拼装
- 会话历史裁剪
- 实时检索结果注入
- 多顾问并发调用
- 结构化输出解析
- 超时、重试、降级
- token 与成本统计

因此，方案里必须把 `LLM Runtime` 视为显式模块，而不是 Chat Service 内部一个模糊步骤。

### 7.2 服务职责

#### 1. API Gateway / BFF

负责：

- 聚合前端接口
- 统一鉴权
- 适配 H5 页面接口粒度

#### 2. Chat Service

负责：

- 顾问对话
- 问题分类
- 调用检索
- 组织提示词
- 生成最终回答

说明：

- Chat Service 负责业务编排
- 真正的模型供应商调用由 `LLM Runtime` 负责
- Chat Service 不应直接耦合某个厂商 SDK

#### 2.1 LLM Runtime

负责：

- 暴露统一的模型调用接口，例如：
  - `generate()`
  - `compare()`
  - `stream()`
- 接收并编排以下上下文：
  - 顾问画像
  - 用户问题
  - 会话历史
  - 检索摘要
  - 输出格式约束
- 将 `SKILL.md` 或结构化 persona profile 编译成模型可消费的上下文
- 按场景选择模型档位：
  - 轻量模型：分类、标题、标签
  - 主模型：单顾问回答、多顾问回答
  - 结构化输出模型调用：JSON schema、工具结果归一化
- 记录运行元数据：
  - provider
  - model
  - prompt tokens
  - completion tokens
  - latency
  - finish reason
  - estimated cost

建议其内部再拆成 4 个子职责：

- `ModelGateway`
- `PromptCompiler`
- `ResponseNormalizer`
- `UsageLogger`

#### 3. Persona Service

负责：

- 顾问信息管理
- 顾问详情
- 顾问标签、分类、版本管理

#### 4. Job Service

负责：

- 蒸馏任务创建
- 任务状态查询
- 队列投递

#### 5. Distill Orchestrator

负责：

- 把当前 `SKILL.md` 里的 Phase 0 到 Phase 4 产品化
- 用状态机或工作流编排方式驱动整个蒸馏过程

#### 6. Ingestion Service

负责：

- 文件上传
- 网页抽取
- 字幕转 transcript
- 原始资料切分清洗

#### 7. Research Service

负责：

- 按 6 个维度组织调研
- 保存中间研究结果

#### 8. Synthesis Service

负责：

- 提炼心智模型
- 形成启发式、风格、价值观与边界
- 生成结构化 persona profile

#### 9. Quality Check Service

负责：

- 把现有规则脚本升级为服务化校验
- 输出质量分与告警项

---

## 8. 关键数据模型

### 8.1 persona

表示一个顾问实体。

建议字段：

- `id`
- `name`
- `slug`
- `type`：person / topic
- `status`：draft / ready / archived
- `summary`
- `avatar_url`
- `tags`
- `latest_version_id`
- `created_at`
- `updated_at`

### 8.2 persona_version

表示顾问的某个版本。

建议字段：

- `id`
- `persona_id`
- `version_no`
- `source_count`
- `primary_source_ratio`
- `research_cutoff_at`
- `quality_score`
- `status`

### 8.3 persona_profile

保存结构化的认知画像。

建议字段：

- `persona_version_id`
- `identity_card`
- `mental_models`
- `decision_heuristics`
- `expression_dna`
- `values`
- `anti_patterns`
- `tensions`
- `honest_boundaries`
- `agentic_protocol`

### 8.4 source_document

表示调研来源。

建议字段：

- `id`
- `persona_version_id`
- `source_type`
- `title`
- `url`
- `storage_path`
- `language`
- `is_primary`
- `credibility_score`

### 8.5 research_note

表示中间调研产物。

建议字段：

- `id`
- `persona_version_id`
- `dimension`
- `content_markdown`
- `source_refs`
- `confidence`

`dimension` 建议直接对应项目里的 6 个维度：

- `writings`
- `conversations`
- `expression_dna`
- `external_views`
- `decisions`
- `timeline`

### 8.6 distill_job

表示蒸馏任务。

建议字段：

- `id`
- `user_id`
- `persona_id`
- `mode`
- `current_phase`
- `progress`
- `status`
- `error_message`
- `created_at`
- `updated_at`

### 8.7 session 与 message

分别表示聊天会话和消息。

---

## 9. AI 流程设计

### 9.1 聊天流程

单顾问聊天推荐采用如下链路：

```mermaid
sequenceDiagram
  participant U as User
  participant H as H5
  participant C as Chat Service
  participant R as Retrieval
  participant L as LLM
  U->>H: 输入问题
  H->>C: send message
  C->>C: 判断问题类型
  alt 需要事实信息
    C->>R: 检索最新事实
    R-->>C: 摘要与证据
  end
  C->>L: 顾问画像 + 问题 + 检索摘要
  L-->>C: 顾问式回答
  C-->>H: 返回消息
```

### 9.1.1 Skill 调用如何落到 LLM

在 H5 版本里，“调用一个顾问 skill”本质上是一条受控的模型调用链：

1. 前端提交问题、目标顾问、会话上下文
2. Chat Service 读取该顾问的结构化画像或编译后的 skill prompt
3. 问题分类器判断是否需要最新事实
4. 如果需要，Retrieval Layer 返回摘要与来源
5. `PromptCompiler` 组装最终上下文：
   - system：顾问身份、边界、回答原则
   - runtime：输出格式、引用规则、不要强答
   - user：当前问题
   - memory：最近几轮会话
   - retrieval：最新事实摘要
6. `LLM Runtime` 调用模型供应商
7. `ResponseNormalizer` 解析输出，得到：
   - answer
   - classification
   - retrieval_used
   - references
   - usage
8. Chat Service 持久化消息与调用元数据，再返回前端

也就是说，skill 产品化依赖 3 个层次共同成立：

- 顾问资产
- prompt 编译规则
- LLM 调用运行时

如果缺少第 3 层，就只停留在“静态 prompt 设想”，还不能算真正的可运行方案。

### 9.1.2 多顾问咨询的 LLM 调度方式

多顾问咨询不建议把多个角色塞进一次调用里。

推荐方式：

- 为每个顾问独立生成上下文
- 由 `LLM Runtime` 并发发起 2-4 次独立调用
- 在应用层聚合结果
- 单个顾问超时或失败时做局部降级，不让整页失败

这样更符合“顾问彼此独立”的产品预期，也更利于后续成本控制与问题排查。

### 9.2 为什么必须做“问题分类”

当前仓库里最有价值的设计之一，是它已经意识到：

- 有些问题只需要认知框架
- 有些问题必须先获取最新事实

因此 H5 版不能只做固定 prompt。

必须做一层分类：

1. 纯框架问题
   - 例如“费曼会怎么解释量子计算”
   - 直接用画像回答

2. 事实型问题
   - 例如“OpenAI 和 Anthropic 现在谁方向更对”
   - 先查最新资料，再让顾问框架分析

3. 混合问题
   - 例如“结合英伟达现在的情况，芒格会不会投”
   - 先取实时背景，再分析

### 9.3 蒸馏流程

建议把当前仓库 Phase 结构保留，映射为后台状态机：

1. `input_routing`
2. `workspace_prepare`
3. `source_ingestion`
4. `multi_research`
5. `research_review`
6. `synthesis`
7. `synthesis_review`
8. `skill_build`
9. `quality_validation`
10. `publish`

### 9.4 调研维度的保留建议

现有仓库的 6 维结构非常适合产品化，不建议改乱。

它既适合机器处理，也适合未来前端展示“生成过程”。

例如用户可以看到：

- 这个顾问读过哪些资料
- 哪些判断来自著作
- 哪些风格来自访谈和公开表达
- 哪些地方仍然信息不足

---

## 10. 如何复用当前仓库资产

### 10.1 直接可复用的内容

1. `examples/` 中已有的人物顾问
2. `references/extraction-framework.md` 的提炼标准
3. `references/skill-template.md` 的结构约束
4. `scripts/srt_to_transcript.py`
5. `scripts/merge_research.py`
6. `scripts/quality_check.py`

### 10.2 建议的重构方式

不是让 Web 直接依赖 `SKILL.md` 文件运行，而是做一次中间层转换：

`SKILL.md / research markdown -> structured JSON profile`

建议输出标准 JSON，例如：

```json
{
  "name": "Steve Jobs",
  "type": "person",
  "identity_card": {},
  "mental_models": [],
  "decision_heuristics": [],
  "expression_dna": {},
  "values": [],
  "anti_patterns": [],
  "boundaries": [],
  "agentic_protocol": {}
}
```

这样前端展示、检索、运行时 prompt 拼装都会更稳定。

### 10.3 现有脚本如何升级

- `srt_to_transcript.py`
  - 继续保留
  - 变为 Ingestion Service 的一个处理器

- `merge_research.py`
  - 逻辑保留
  - 输出从纯 markdown 表改为结构化 review summary

- `quality_check.py`
  - 规则保留
  - 变为质量校验 API 或任务节点

---

## 11. 推荐技术选型

### 11.1 前端

推荐：

- `Next.js`
- `TypeScript`
- `Tailwind CSS`
- `shadcn/ui` 或自定义设计系统

原因：

- H5 响应式成熟
- 兼容 SEO 和分享页
- 后续可扩展到 App WebView

### 11.2 后端

两套都可行：

#### 方案 A：Node.js 技术栈

- `NestJS`
- `PostgreSQL`
- `Redis`
- `BullMQ`

优点：

- 前后端统一 TS
- 工程协作效率高

#### 方案 B：Python 技术栈

- `FastAPI`
- `PostgreSQL`
- `Redis`
- `Celery` 或 `RQ`

优点：

- 更方便整合现有 Python 脚本
- 更贴近 AI / 资料处理工作流

如果团队以产品交付速度为先，我更建议：

> 前端 `Next.js` + 后端 `FastAPI`

因为这个产品的核心复杂度在 AI 工作流，而不是纯业务 API。

### 11.3 存储与检索

- `PostgreSQL`：业务主库
- `S3 / OSS`：文件存储
- `Redis`：任务队列和缓存
- `pgvector`：检索增强，先够用

---

## 12. 非功能性设计

### 12.1 性能

聊天页面目标：

- 首 token 尽量控制在 2-5 秒
- 长回答流式返回

蒸馏任务目标：

- 前台提交后立即返回任务页
- 后台异步执行

### 12.2 成本控制

蒸馏任务会明显高于普通聊天成本，建议：

- 第一阶段仅开放官方顾问
- 自建顾问放到会员或积分机制后
- 对单次蒸馏设置配额或限次

### 12.3 可解释性

这是产品可信度关键，建议在回答页适度展示：

- 回答基于哪些心智模型
- 是否引用了实时资料
- 顾问的知识截止时间

### 12.4 风险控制

必须保留：

- 诚实边界
- 知识时间边界
- “这不是本人，只是基于公开资料蒸馏”的说明

---

## 13. 版本规划

### V1：顾问对话 MVP

目标：

- 让用户和现成顾问高质量对话

范围：

- 首页
- 顾问详情
- 单聊
- 多顾问咨询
- 登录与历史记录

### V2：顾问工作台

目标：

- 支持用户创建自己的顾问

范围：

- 创建流程
- 上传资料
- 任务进度
- 顾问生成页

### V3：顾问生态

目标：

- 形成可复用顾问市场和分享机制

范围：

- 分享页
- 顾问模板库
- 团队/组织顾问
- 版本更新与协作

---

## 14. 开发优先级建议

### 第一优先级

1. 先把 `examples/` 转成结构化 JSON
2. 搭建 persona API
3. 搭建 chat runtime
4. 做 H5 单聊和多顾问页面

### 第二优先级

1. 加实时检索链路
2. 加历史记录与收藏
3. 优化 prompt 和人物一致性

### 第三优先级

1. 做蒸馏工作流服务化
2. 加文件上传和资料处理
3. 加任务进度和 review 页面

---

## 15. 最终建议

这个项目最值得产品化的，不是“角色扮演”本身，而是两点：

1. 用结构化认知框架替代普通聊天人格
2. 用“先研究、后判断”的 Agentic 机制提升回答可信度

因此，H5 版最正确的做法不是做成一个花哨的名人聊天页面，而是做成一个：

> 可以切换思维视角、带研究能力、能持续进化的顾问系统

如果只做第一版，我建议聚焦一句话：

> 让用户先用上 10 个高质量顾问，而不是先让用户自己造第 11 个顾问。

这条路线最稳，也最符合这个仓库当前已经拥有的资产。
